"""Plan/install separate open-source environments on Ubuntu 24.04. GAMMA is excluded."""
from pathlib import Path
import argparse,hashlib,json,os,platform,shutil,subprocess,urllib.request
SCIENCE=["python=3.11","numpy","scipy","networkx","rasterio","geopandas","pyproj","h5py","mintpy","gmt","ghostscript","gdal","pysolid","cdsapi","asf_search","hyp3_sdk","reportlab","pyyaml","pypdf"]
ISCE=["isce2"]
def commands(conda,prefix):
    return [[conda,"create","--yes","--prefix",str(prefix/"science"),"--override-channels","-c","conda-forge",*SCIENCE],
            [conda,"create","--yes","--prefix",str(prefix/"isce"),"--override-channels","-c","conda-forge",*ISCE]]
def bootstrap(prefix):
    arch={"x86_64":"x86_64","aarch64":"aarch64"}.get(platform.machine())
    if not arch:raise ValueError("Unsupported Miniforge architecture")
    name="Miniforge3-Linux-"+arch+".sh"
    url="https://github.com/conda-forge/miniforge/releases/latest/download/"+name
    cache=prefix/"installers";cache.mkdir(parents=True,exist_ok=True)
    script=cache/name
    with urllib.request.urlopen(url+".sha256",timeout=60) as r:expected=r.read().decode().split()[0]
    if len(expected)!=64:raise ValueError("Invalid official checksum")
    with urllib.request.urlopen(url,timeout=120) as r,script.open("wb") as f:shutil.copyfileobj(r,f)
    if hashlib.sha256(script.read_bytes()).hexdigest()!=expected:raise ValueError("Installer checksum mismatch")
    target=prefix/"miniforge"
    if target.exists():raise FileExistsError("Miniforge prefix exists")
    subprocess.run(["bash",str(script),"-b","-p",str(target)],check=True)
    return str(target/"bin/conda")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prefix",type=Path,required=True);p.add_argument("--conda",default=shutil.which("conda"))
    p.add_argument("--bootstrap-miniforge",action="store_true");p.add_argument("--apply",action="store_true");a=p.parse_args()
    prefix=a.prefix.expanduser().resolve()
    print(json.dumps({"commands":commands(a.conda or "<conda>",prefix),"gamma":"User-installed commercial software; excluded","apply":a.apply},indent=2))
    if not a.apply:return
    osinfo=Path("/etc/os-release").read_text() if Path("/etc/os-release").exists() else ""
    if 'ID=ubuntu' not in osinfo or 'VERSION_ID="24.04"' not in osinfo:raise RuntimeError("Ubuntu 24.04 required")
    if prefix==Path(prefix.anchor):raise ValueError("Choose a dedicated runtime prefix")
    for name in ["science","isce"]:
        if (prefix/name).exists():raise FileExistsError("Existing environment will not be overwritten")
    conda=a.conda
    if not conda:
        if not a.bootstrap_miniforge:raise RuntimeError("Set --conda or request --bootstrap-miniforge")
        conda=bootstrap(prefix)
    prefix.mkdir(parents=True,exist_ok=True)
    for command in commands(conda,prefix):subprocess.run(command,check=True)
    for name in ["science","isce"]:
        result=subprocess.check_output([conda,"list","--explicit","--prefix",str(prefix/name)],text=True)
        (prefix/(name+"-explicit.txt")).write_text(result)
    print("Environments installed. Run doctor and record installed versions; no GAMMA was installed.")
if __name__=="__main__":main()
