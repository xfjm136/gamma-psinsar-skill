"""Run reviewed per-dataset adapters in the same order as the bilingual workflow."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
from project_config import load,confined
from doctor import doctor
SPEC=json.loads((Path(__file__).with_name("workflow_spec.json")).read_text(encoding="utf-8"))
def sha(path):
    digest=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(4*1024**2),b""):digest.update(block)
    return digest.hexdigest()
def encode(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix(path.suffix+".pending")
    temp.write_text(json.dumps(value,indent=2)+"\n");temp.replace(path)

class Pipeline:
    def __init__(self,path):
        self.cfg,self.root=load(path)
        self.spec={s["id"]:s for s in SPEC}
    def receipt(self,key):return self.root/"03_qc/stage_receipts"/(key+".json")
    def settings(self,key):return self.cfg["stages"][key]
    def signature(self,key):
        stage=self.settings(key)
        commands=stage["commands"]
        if any(not isinstance(c,list) or not c or not all(isinstance(a,str) for a in c) for c in commands):
            raise ValueError("Use nonempty command argument arrays, not shell strings")
        data={k:self.cfg[k] for k in ["metric_crs","period_utc","tracks","height_bounds_m","dem_vertical_datum","reference_groups","parameters"]}
        aoi=confined(self.root,self.cfg["aoi_geojson"])
        inputs={"configured_aoi":sha(aoi)}
        for name in stage["inputs"]:
            p=confined(self.root,name)
            if not p.is_file():raise FileNotFoundError("Required stage input is missing")
            inputs[name]=sha(p)
        deps={}
        for dep in self.spec[key]["depends_on"]:
            self.validate_receipt(dep);deps[dep]=sha(self.receipt(dep))
        return encode({"science":data,"commands":commands,"inputs":inputs,"dependencies":deps,
                       "outputs":stage["outputs"],"evidence":stage["evidence"]})
    def validate_receipt(self,key):
        p=self.receipt(key)
        if not p.is_file():raise ValueError("Required upstream stage has no receipt: "+key)
        r=json.loads(p.read_text())
        if r["signature"]!=self.signature(key):raise ValueError("Upstream inputs/model changed: "+key)
        for name,digest in r["artifacts"].items():
            f=confined(self.root,name)
            if not f.is_file() or sha(f)!=digest:raise ValueError("Upstream artifact changed: "+key)
        return r
    def evidence(self,key):
        stage=self.settings(key)
        if not stage["evidence"]:raise ValueError("Declare measured evidence report: "+key)
        p=confined(self.root,stage["evidence"]);report=json.loads(p.read_text())
        if report.get("stage")!=key or report.get("status")!="passed":raise ValueError("Stage did not pass measured evidence: "+key)
        for check in self.spec[key]["evidence_checks"]:
            v=report.get("checks",{}).get(check)
            if not isinstance(v,dict) or v.get("passed") is not True:raise ValueError("Missing/failed evidence: "+check)
            if v.get("artifact") not in stage["inputs"]+stage["outputs"]:
                raise ValueError("Evidence artifact must be a declared stage input/output")
            artifact=confined(self.root,v.get("artifact",""))
            if not artifact.is_file() or v.get("sha256")!=sha(artifact):raise ValueError("Evidence artifact not verified")
        return report
    def execute(self,key,rerun=False):
        if not doctor(self.cfg)["ready"]:raise RuntimeError("Environment/account/GAMMA prerequisites are not ready")
        spec=self.spec[key];stage=self.settings(key)
        if not stage["outputs"] or not stage["evidence"]:raise ValueError("Declare outputs and evidence before running")
        for name in [*stage["outputs"],stage["evidence"]]:confined(self.root,name)
        signature=self.signature(key)
        if self.receipt(key).exists() and not rerun:
            self.validate_receipt(key);return "verified-existing"
        if key=="freeze":
            if stage["commands"]:raise ValueError("Freeze is built in; do not supply ignored command overrides")
            artifact=confined(self.root,stage["outputs"][0])
            locked={"signature":signature,"training_dependencies":{d:sha(self.receipt(d)) for d in spec["depends_on"]}}
            save(artifact,locked)
            save(confined(self.root,stage["evidence"]),{"stage":key,"status":"passed","checks":{
                "frozen_before_validation":{"passed":True,"artifact":stage["outputs"][0],"sha256":sha(artifact)}}})
        else:
            if not stage["commands"]:raise ValueError("No reviewed real-data adapter configured: "+key)
            env=os.environ.copy()
            private=Path(self.cfg["private_credentials_dir"])
            env["NETRC"]=str(private/"earthdata.netrc");env["CDSAPI_RC"]=str(private/"cdsapirc")
            # Commands never carry credential values; adapters must also avoid echoing them.
            logs=self.root/"00_project/private_logs";logs.mkdir(parents=True,exist_ok=True,mode=0o700)
            log=logs/(key+".log")
            fd=os.open(log,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
            with os.fdopen(fd,"wb") as stream:
                for command in stage["commands"]:
                    result=subprocess.run(command,cwd=self.root,env=env,stdout=stream,stderr=subprocess.STDOUT)
                    if result.returncode:raise RuntimeError("Stage command failed; inspect private log locally: "+key)
        self.evidence(key)
        artifacts={}
        for name in [*stage["outputs"],stage["evidence"]]:
            f=confined(self.root,name)
            if not f.is_file():raise FileNotFoundError("Declared output missing")
            artifacts[name]=sha(f)
        save(self.receipt(key),{"stage":key,"signature":signature,"artifacts":artifacts})
        return "completed"
    def plan(self):
        return [{"stage":s["id"],"depends_on":s["depends_on"],
                 "adapter_configured":bool(self.settings(s["id"])["commands"]) or s["id"]=="freeze",
                 "evidence_checks":s["evidence_checks"]} for s in SPEC]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=["plan","run"])
    p.add_argument("--config",required=True,type=Path);p.add_argument("--until",choices=[s["id"] for s in SPEC],default="export")
    p.add_argument("--rerun",action="store_true");a=p.parse_args();pipe=Pipeline(a.config)
    if a.mode=="plan":print(json.dumps(pipe.plan(),ensure_ascii=False,indent=2));return
    for spec in SPEC:
        print(spec["id"],pipe.execute(spec["id"],a.rerun),flush=True)
        if spec["id"]==a.until:break
if __name__=="__main__":main()
