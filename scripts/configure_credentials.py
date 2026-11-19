"""Prompt locally; store provider credentials outside repository/project with mode 0600."""
from pathlib import Path
import argparse,getpass,json,os

def save_private(path,content):
    path=Path(path).expanduser().resolve()
    repo=Path(__file__).resolve().parents[1]
    if path.is_relative_to(repo): raise ValueError("Credential location must be outside this repository")
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:f.write(content)
    os.chmod(path,0o600)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("provider",choices=["earthdata","cds","cdse"])
    p.add_argument("--directory",type=Path,default=Path.home()/".config/psinsar")
    a=p.parse_args()
    if not os.isatty(0): raise ValueError("Use an interactive Ubuntu terminal; do not pass secrets as arguments")
    if a.provider=="earthdata":
        user=getpass.getpass("Earthdata username (hidden): ")
        password=getpass.getpass("Earthdata password (hidden): ")
        if not user or not password or any(c.isspace() for c in user+password):
            raise ValueError("Empty or whitespace credentials need manual provider-native configuration")
        save_private(a.directory/"earthdata.netrc",f"machine urs.earthdata.nasa.gov login {user} password {password}\n")
    elif a.provider=="cds":
        token=getpass.getpass("CDS personal access token (hidden): ")
        if not token or any(c.isspace() for c in token): raise ValueError("Invalid token format")
        save_private(a.directory/"cdsapirc","url: https://cds.climate.copernicus.eu/api\nkey: "+token+"\n")
    else:
        user=getpass.getpass("CDSE username (hidden): ")
        password=getpass.getpass("CDSE password (hidden): ")
        if not user or not password: raise ValueError("Empty credentials")
        save_private(a.directory/"cdse.json",json.dumps({"username":user,"password":password})+"\n")
    print("Private provider configuration written. Live access and terms still require validation.")
if __name__=="__main__":main()
