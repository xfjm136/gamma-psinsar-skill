import copy,hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/"scripts"))
from fit_epochs import solve
from gamma_fit_arcs import validate_fit
from ps_math import temporal_system,network_cycles,integrate_confidence_forest,spatial_closure
from project_config import load,confined
from configure_credentials import save_private
from setup_environment import commands
from pipeline import Pipeline,SPEC,sha
from release_check import scan

class NumericalTests(unittest.TestCase):
    def test_joint_fit_retains_nonlinear_motion(self):
        t=np.linspace(0,3,20)
        h=np.column_stack([np.sin(t*3),np.cos(t*2)])
        v=np.array([.005,-.009]);height=np.array([3.,-2.]);s=-.0044
        residual=[]
        for i in range(2):
            design=np.column_stack([np.ones(len(t)),t/s,h[:,i]])
            z=np.sin(t*11+i)
            residual.append(z-design@np.linalg.lstsq(design,z,rcond=None)[0])
        residual=np.column_stack(residual)*.2
        phase=t[:,None]/s*v+h*height+residual
        out=solve(phase,h,t,s)
        np.testing.assert_allclose(out["velocity_m_year"],v,atol=1e-12)
        np.testing.assert_allclose(out["residual_height_m"],height,atol=1e-10)
        expected=(phase-h*height-(phase-h*height)[0])*s
        np.testing.assert_allclose(out["displacement_toward_m"],expected,atol=1e-11)
        self.assertGreater(np.max(abs(out["displacement_toward_m"]-t[:,None]*v)),1e-4)
    def test_degenerate_height_is_flagged(self):
        t=np.arange(6.)
        out=solve(t[:,None],t[:,None]*2,t,.004)
        self.assertFalse(out["identifiable"][0])
    def test_bad_scale_and_incomplete_observations(self):
        t=np.arange(6.)
        for scale in [0,float("nan")]:
            with self.assertRaises(ValueError):solve(t[:,None],np.sin(t)[:,None],t,scale)
        with self.assertRaises(ValueError):solve(np.full((6,1),np.nan),t[:,None],t,.004)
    def test_temporal_network_recovery_and_disconnect(self):
        dates=["a","b","c"]
        pairs=[{"reference":"a","secondary":"b"},{"reference":"b","secondary":"c"},{"reference":"a","secondary":"c"}]
        a,inv=temporal_system(dates,pairs,"a")
        epoch=np.array([[0.,0.],[1.,2.],[3.,4.]])
        np.testing.assert_allclose(inv@(a@epoch),epoch,atol=1e-12)
        with self.assertRaises(ValueError):temporal_system(dates,pairs[:1],"a")
    def test_integer_cycle_difference_is_retained(self):
        edges=np.array([[0,1],[0,2],[1,2]])
        field=np.array([[0.,1.,3.]])
        phase=field[:,edges[:,0]]-field[:,edges[:,1]]
        report=spatial_closure(edges,phase)
        self.assertEqual(report["triangle"]["nonzero_integer_cycle_differences"],0)
        phase[0,0]+=2*np.pi
        report=spatial_closure(edges,phase)
        self.assertGreater(report["triangle"]["nonzero_integer_cycle_differences"],0)

class GammaReconstructionTests(unittest.TestCase):
    def test_native_model_reconstruction_and_failure(self):
        rate=np.array([.01,-.02]);height=np.array([2.,3.])
        time=np.arange(4.)[:,None];response=np.array([[1.,2.],[2.,1.],[3.,4.],[4.,3.]])
        residual=np.ones((4,2))*.1
        unwrapped=time*rate+response*height+residual
        report=validate_fit(unwrapped,residual,rate,height,time,response,1e-6)
        self.assertLess(report["reconstruction_p95_rad"],1e-9)
        with self.assertRaises(ValueError):validate_fit(unwrapped+1,residual,rate,height,time,response,1e-6)

class ConfigFixture(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.root=self.base/"project";self.root.mkdir()
        self.cfg=json.loads((BASE/"templates/project.example.json").read_text(encoding="utf-8"))
        self.cfg.update(project_root=str(self.root),metric_crs="EPSG:32755",dem_vertical_datum="WGS84 ellipsoid",
            private_credentials_dir=str(self.base/"private"),reference_groups=[{"id":"reference_area","geometry":"reference.geojson"}],
            period_utc={"start":"2024-01-01T00:00:00Z","end":"2024-12-31T23:59:59Z"},
            tracks=[{"id":"track_x","training_dates":["2024-01-01","2024-02-01","2024-03-01","2024-04-01"],
                     "holdout_dates":["2024-05-01"],"reference_date":"2024-01-01"}],aoi_geojson="aoi.geojson")
        (self.root/"aoi.geojson").write_text(json.dumps({"type":"Polygon","coordinates":[[[148,-35],[148.1,-35],[148.1,-34.9],[148,-34.9],[148,-35]]]}))
        self.path=self.base/"config.json";self.write()
    def write(self):
        self.path.write_text(json.dumps(self.cfg),encoding="utf-8")
    def test_southern_hemisphere_configuration(self):
        cfg,root=load(self.path)
        self.assertEqual(root,self.root)
    def test_geographic_crs_is_rejected(self):
        self.cfg["metric_crs"]="EPSG:4326";self.write()
        with self.assertRaises(ValueError):load(self.path)
    def test_partition_overlap_is_rejected(self):
        self.cfg["tracks"][0]["holdout_dates"]=["2024-01-01"];self.write()
        with self.assertRaises(ValueError):load(self.path)
    def test_credentials_inside_project_are_rejected(self):
        self.cfg["private_credentials_dir"]=str(self.root/"private");self.write()
        with self.assertRaises(ValueError):load(self.path)
    def test_path_escape(self):
        with self.assertRaises(ValueError):confined(self.root,"../outside")
    def test_private_files_refuse_overwrite(self):
        dest=self.base/"private"/"test-account"
        save_private(dest,"unit-test-only\n")
        with self.assertRaises(FileExistsError):save_private(dest,"replacement")
        if os.name=="posix":self.assertEqual(dest.stat().st_mode&0o777,0o600)
    def test_installer_plan_is_isolated_and_excludes_gamma(self):
        cmd=commands("conda",self.base/"runtime")
        self.assertIn("mintpy",cmd[0]);self.assertIn("gmt",cmd[0]);self.assertIn("isce2",cmd[1])
        self.assertFalse(any("gamma" in part.lower() for row in cmd for part in row))
        self.assertFalse((self.base/"runtime").exists())

class PipelineTests(ConfigFixture):
    def prepare(self):
        adapter=self.root/"test_adapter.py"
        adapter.write_text("""import sys,json,hashlib
from pathlib import Path
stage=sys.argv[1];checks=json.loads(sys.argv[2])
artifact=Path('output')/(stage+'.txt');artifact.parent.mkdir(exist_ok=True)
artifact.write_text('synthetic test measurement: '+stage)
digest=hashlib.sha256(artifact.read_bytes()).hexdigest()
report={'stage':stage,'status':'passed','checks':{k:{'passed':True,'artifact':artifact.as_posix(),'sha256':digest} for k in checks}}
Path('output/'+stage+'.json').write_text(json.dumps(report))
""")
        for spec in SPEC:
            key=spec["id"]
            if key=="freeze":continue
            self.cfg["stages"][key]={"commands":[[sys.executable,str(adapter),key,json.dumps(spec["evidence_checks"])]],
                "inputs":["test_adapter.py","aoi.geojson"],"outputs":["output/"+key+".txt"],"evidence":"output/"+key+".json"}
        self.write()
        return Pipeline(self.path)
    def test_no_adapter_is_blocked(self):
        pipe=Pipeline(self.path)
        with patch("pipeline.doctor",return_value={"ready":True}):
            with self.assertRaises(ValueError):pipe.execute("inventory")
    def test_missing_runtime_blocks_real_commands(self):
        pipe=self.prepare()
        with patch("pipeline.doctor",return_value={"ready":False}):
            with self.assertRaises(RuntimeError):pipe.execute("inventory")
        self.assertFalse((self.root/"output").exists())
    def test_order_hash_invalidation_and_freeze(self):
        pipe=self.prepare()
        with patch("pipeline.doctor",return_value={"ready":True}):
            with self.assertRaises(ValueError):pipe.execute("independent_validation")
            for spec in SPEC:pipe.execute(spec["id"])
            self.assertEqual(pipe.execute("export"),"verified-existing")
            # Any training-model change invalidates the whole freeze chain.
            pipe.cfg["parameters"]["coherence_primary"]=.8
            with self.assertRaises(ValueError):pipe.validate_receipt("freeze")
    def test_changed_output_cannot_be_reused(self):
        pipe=self.prepare()
        with patch("pipeline.doctor",return_value={"ready":True}):
            pipe.execute("inventory")
            (self.root/"output/inventory.txt").write_text("tampered synthetic result")
            with self.assertRaises(ValueError):pipe.execute("inventory")
    def test_failed_and_undeclared_evidence(self):
        pipe=self.prepare()
        with patch("pipeline.doctor",return_value={"ready":True}):pipe.execute("inventory")
        evidence=self.root/"output/inventory.json"
        report=json.loads(evidence.read_text())
        check=next(iter(report["checks"]))
        report["checks"][check]["passed"]=False;evidence.write_text(json.dumps(report))
        with self.assertRaises(ValueError):pipe.evidence("inventory")
        report["checks"][check]["passed"]=True
        other=self.root/"other.txt";other.write_text("fixture")
        report["checks"][check].update(artifact="other.txt",sha256=sha(other))
        evidence.write_text(json.dumps(report))
        with self.assertRaises(ValueError):pipe.evidence("inventory")

class ReleaseTests(unittest.TestCase):
    def test_diagram_mapping_covers_workflow(self):
        mapping=json.loads((BASE/"assets/figure_stage_map.json").read_text())
        self.assertEqual(set(mapping["nodes"].values())|set(mapping["annotations"].values()),{s["id"] for s in SPEC})
        for lang in ["zh","en"]:
            for ext in ["svg","pdf","png","mmd"]:self.assertTrue((BASE/f"assets/figures/workflow_{lang}.{ext}").is_file())
    def test_scanner_rejects_tokens_and_private_artifacts(self):
        with tempfile.TemporaryDirectory() as name:
            folder=Path(name);(folder/"example.txt").write_text("gh"+"p_"+"x"*36)
            self.assertTrue(scan(folder))
            (folder/"example.txt").unlink();(folder/".netrc").write_text("fixture")
            self.assertTrue(scan(folder))
    def test_public_tree_is_clean(self):
        self.assertEqual(scan(BASE),[])
if __name__=="__main__":unittest.main()
