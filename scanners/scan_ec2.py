"""Run the project's two offline static checks once per dataset on Amazon Linux."""
import csv,hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
from importlib.metadata import version

root=Path(__file__).resolve().parent
os.chdir(root)
name=sys.argv[1]
folder={'seeded':'seeded','real':'sample'}[name]
source=root/'data'/folder
expected={'seeded':30,'real':474}[name]
files=sorted(source.rglob("*.tf"))
assert len(files)==expected and not any(p.is_symlink() for p in source.rglob("*"))
assert version("checkov")=="3.4.15"
image=re.search(r'KICS = "(checkmarx/kics@sha256:[a-f0-9]{64})"',Path("src/run_scanners.py").read_text()).group(1)
raw=root/'scans/raw'
raw.mkdir(exist_ok=True,parents=True)
ev=root/'evidence'
ev.mkdir(exist_ok=True)
(ev/f'{name}-inputs.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(root)}\n' for f in files))
env=dict(os.environ,PYTHONUTF8='1',LOG_LEVEL='ERROR',AWS_EC2_METADATA_DISABLED='true',CHECKOV_SKIP_DOWNLOAD='true')
commands={
 'checkov':[sys.executable,'-m','checkov.main','-d','.','--framework','terraform','--compact','--skip-download','-o','json','--soft-fail'],
 'kics':['sudo','-n','docker','run','--rm','--network','none','--cap-drop','ALL','--security-opt=no-new-privileges','--user',f'{os.getuid()}:{os.getgid()}','-v',f'{source}:/in:ro','-v',f'{raw}:/out',image,'scan','-p','/in','-t','Terraform','--report-formats','json','-o','/out','--output-name',f'kics_{name}','--ignore-on-exit','results','--disable-secrets','--no-progress']
}
for tool,cmd in commands.items():
    if len(sys.argv)>2 and tool!=sys.argv[2]:continue
    dest=raw/f'{tool}_{name}.json'
    if dest.is_file() and dest.stat().st_size:
        raise SystemExit(f'Output already exists at {dest.name}')
    start=datetime.now(timezone.utc).isoformat()
    t=time.perf_counter()
    with (dest if tool=="checkov" else ev/f'{tool}_{name}.log').open('wb') as out,(ev/f'{tool}_{name}.err').open('wb') as err:
        task=subprocess.run(cmd,cwd=source if tool=='checkov' else root,env=env,stdout=out,stderr=err)
    result=dict(dataset=name,tool=tool,seconds=round(time.perf_counter()-t,2),exit_code=task.returncode,started_utc=start,files=len(files))
    if task.returncode or not dest.exists() or not dest.stat().st_size:
        print(result,flush=True)
        raise SystemExit(1)
    report=json.loads(dest.read_bytes())
    if tool=='checkov':
        blocks=report if isinstance(report,list) else [report]
        result['findings']=sum(len(b['results']['failed_checks']) for b in blocks)
        result['parse_errors']=sum(len(b['results'].get('parsing_errors',[])) for b in blocks)
    else:
        result['findings']=sum(len(q['files']) for q in report['queries'])
        for k in ['files_scanned','files_parsed','queries_failed_to_execute','queries_failed','failed_to_scan_files']:
            if isinstance(report.get(k),int):result[k]=report[k]
    result['sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
    (ev/f'{tool}_{name}.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)
