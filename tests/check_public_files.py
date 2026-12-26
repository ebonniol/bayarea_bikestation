'''Check tracked and candidate files without printing potential secret values.'''
import subprocess
from pathlib import Path
import json
import re

pattern = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{70,}|AKIA[A-Z0-9]{16}|sk-proj-[\w-]{40,}|AIza[\w-]{35}")
files = subprocess.check_output(["git","ls-files","-co","--exclude-standard","-z"]).decode().split("\0")
paths = [Path(name) for name in files if name and Path(name).is_file()]
hits = []
for p in paths:
    data = p.read_bytes()
    if p.suffix in {".csv",".json",".py",".md",".js",".css",".html",".ipynb",".txt"}:
        text = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
        data = text.encode()
    if p.suffix in {".json",".ipynb"}:
        json.loads(data)
    if pattern.search(data) or p.suffix in {".lic",".pem",".key",".parquet"} or p.name.startswith(".env") or p.parts[0]=="dataset":
        hits.append(str(p))
print("files",len(paths),"bytes",sum(p.stat().st_size for p in paths),"flags",hits)
print("largest",sorted([(p.stat().st_size,str(p)) for p in paths],reverse=True)[:6])
assert not hits
