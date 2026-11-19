"""Scan a public release without printing potential secret values."""
from pathlib import Path
import argparse,ast,json,re,subprocess,sys
SECRET_PATTERNS=[
 r"\bgh[pousr]_[A-Za-z0-9]{20,}\b",
 r"\bgithub_pat_[A-Za-z0-9_]{20,}\b",
 r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----",
 r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\b",
 r"(?im)^\s*(?:password|api_key|access_token|oauth_token)\s*[:=]\s*[\"']?(?!<|null|None|false)[A-Za-z0-9/+_=-]{10,}",
]
PRIVATE_NAMES={".netrc",".cdsapirc","hosts.yml","project.json","credentials.json",".env"}
def scan(root,staged=False):
    issues=[]
    if staged:
        result=subprocess.run(["git","diff","--cached","--name-only","--diff-filter=ACMR","-z"],cwd=root,capture_output=True,check=True)
        names=[n for n in result.stdout.decode().split("\0") if n]
        files=[(name,subprocess.check_output(["git","show",":"+name],cwd=root)) for name in names]
    else:
        files=[(p.relative_to(root).as_posix(),p.read_bytes()) for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts and "__pycache__" not in p.parts and p.suffix!=".pyc"]
    for name,data in files:
        path=Path(name)
        if path.name in PRIVATE_NAMES or any(k in path.parts for k in ["private","projects","private_logs"]):
            issues.append({"file":name,"reason":"private artifact name"})
        if path.suffix in {".gpkg",".npz",".h5",".tif",".tiff",".slc",".rslc"}:
            issues.append({"file":name,"reason":"scientific/private data artifact"})
        try:text=data.decode("utf-8")
        except UnicodeDecodeError:continue
        for i,pat in enumerate(SECRET_PATTERNS):
            if re.search(pat,text):issues.append({"file":name,"reason":"potential credential pattern "+str(i)})
        if re.search(r"(?:[A-Z]:[/\\](?:Users|Documents|Desktop)|/ho[m]e/[^/$< \n]+/|/mnt/[a-z]/)",text):
            issues.append({"file":name,"reason":"personal filesystem binding"})
        if path.suffix==".py":
            try:ast.parse(text,filename=name)
            except SyntaxError:issues.append({"file":name,"reason":"invalid Python syntax"})
    return issues
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--staged",action="store_true");a=p.parse_args()
    issues=scan(a.root.resolve(),a.staged)
    print(json.dumps({"passed":not issues,"issues":issues},indent=2));sys.exit(bool(issues))
