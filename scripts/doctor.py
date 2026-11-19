"""Read-only Ubuntu/runtime/account preflight; never print credentials."""
import argparse,importlib.util,json,os,platform,subprocess,sys
from pathlib import Path

def imported(executable,module):
    if not executable: return False
    try:
        return subprocess.run([executable,"-c","import "+module],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=45).returncode==0
    except (OSError,subprocess.TimeoutExpired): return False

def probe_command(command):
    if not command: return False
    try:
        return subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20).returncode==0
    except (OSError,subprocess.TimeoutExpired): return False

def private_file(path):
    try:return path.is_file() and (path.stat().st_mode & 0o077)==0
    except OSError:return False

def doctor(cfg=None):
    cfg=cfg or {};runtime=cfg.get("runtime",{})
    osinfo={}
    release=Path("/etc/os-release")
    if release.is_file():
        for line in release.read_text().splitlines():
            if "=" in line:
                k,v=line.split("=",1);osinfo[k]=v.strip('"')
    ubuntu=osinfo.get("ID")=="ubuntu" and osinfo.get("VERSION_ID")=="24.04"
    science=runtime.get("science_python") or sys.executable
    isce=runtime.get("isce_python") or science
    gmt=runtime.get("gmt") or str(Path(science).parent/"gmt")
    packages={m:imported(science,m) for m in ["numpy","scipy","networkx","rasterio","pyproj","mintpy","pysolid","cdsapi","asf_search","hyp3_sdk"]}
    gamma=runtime.get("gamma_home") or os.environ.get("GAMMA_HOME")
    gamma_commands={name: bool(gamma and (Path(gamma)/module/"bin"/name).is_file()) for name,module in [
        ("par_S1_SLC","ISP"),("def_mod_pt","IPTA"),("mcf_pt","IPTA")]}
    private=Path(cfg.get("private_credentials_dir") or Path.home()/".config/psinsar")
    providers=cfg.get("required_providers",[])
    filenames={"earthdata":"earthdata.netrc","cds":"cdsapirc","cdse":"cdse.json"}
    accounts={p:private_file(private/filenames[p]) for p in providers if p in filenames}
    license_attested=runtime.get("gamma_license_smoke_passed") is True
    result={"ubuntu_24_04":ubuntu,"architecture":platform.machine(),"packages":packages,
        "isce2":imported(isce,"isce"),"gmt":probe_command([gmt,"--version"]),
        "gamma_commands":gamma_commands,"gamma_license_user_smoke_attested":license_attested,
        "credential_files_private":accounts,
        "limitations":["File checks do not prove authentication or dataset terms acceptance.",
                      "GAMMA license requires a user-authorized real smoke operation."]}
    result["ready"]=ubuntu and all(packages.values()) and result["isce2"] and result["gmt"] and all(gamma_commands.values()) and license_attested and len(accounts)==len(providers) and all(accounts.values())
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--config");a=p.parse_args()
    cfg=json.loads(Path(a.config).read_text()) if a.config else None
    result=doctor(cfg);print(json.dumps(result,indent=2));sys.exit(0 if result["ready"] else 2)
