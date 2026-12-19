"""Produce a separate copy of the frozen sample with literal passwords and similar defaults removed."""
import sys, re,zipfile,hashlib,json
from pathlib import Path
import hcl2
base=Path(sys.argv[1])/'data'/'sample'
out=Path(__file__).resolve().parent
fields=re.compile(r'(?im)^(\s*[\w.-]*(?:password|passwd|access_key|private_key|api_key|client_secret|token_key|cluster_secret|auth_token|secret_key)\s*=\s*")((?:\\.|[^"\\$\r\n])+)(")')
varblock=re.compile(r'(?im)^\s*variable\s+"[^"]*(?:password|passwd|access_key|private_key|api_key|token|secret)[^"]*"\s*\{[^}]*')
default=re.compile(r'(?im)^(\s*default\s*=\s*")((?:\\.|[^"\\$\r\n])+)(")')
report=[]
files=sorted(base.glob('real_*/*.tf'))
assert len(files)==474 and len({f.parent for f in files})==120
with zipfile.ZipFile(out/'sample-redacted.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in files:
        assert not f.is_symlink()
        name=f.relative_to(base).as_posix()
        text=f.read_bytes().decode('utf-8')
        before=text
        def repl(m):
            return m[1]+'REDACTED_FOR_ANALYSIS'+m[3]
        text=fields.sub(repl,text)
        text=varblock.sub(lambda m:default.sub(repl,m[0]),text)
        if text!=before:
            assert len(text.splitlines())==len(before.splitlines())
            try: hcl2.loads(text+'\n')
            except Exception: raise SystemExit('cannot parse masked copy of '+name)
            report.append(dict(file=name,lines=[i for i,(a,b) in enumerate(zip(before.splitlines(),text.splitlines()),1) if a!=b]))
        assert not re.search(r'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----|(?:AKIA|ASIA)[0-9A-Z]{16}|gh[psor]_[a-zA-Z0-9]{35,}|xox[baprs]-\d{8,}',text)
        z.writestr('data/sample/'+name,text.encode())
(out/'redactions.json').write_text(json.dumps(report,indent=2)+'\n')
print(len(report),sum(len(r['lines']) for r in report),hashlib.sha256((out/'sample-redacted.zip').read_bytes()).hexdigest())
print([(r['file'],r['lines']) for r in report])
