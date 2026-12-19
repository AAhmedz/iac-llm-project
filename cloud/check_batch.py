"""Run from the S1 EC2 project folder with the scanner venv activated."""
from pathlib import Path
import sys,os,subprocess,json,time,zipfile,re,shutil,hashlib,collections
import hcl2
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import boto3
root=Path.cwd()
s3=boto3.client('s3',region_name='eu-north-1')
bucket=os.environ['PROJECT_BUCKET']  # export PROJECT_BUCKET=<your bucket> first
ref='results/s1/20261218-2048/'
def fetch(key):
    return s3.get_object(Bucket=bucket,Key=key)['Body'].read()
def save(name,data):
    s3.put_object(Bucket=bucket,Key='results/phase2/'+name,Body=data,ServerSideEncryption='AES256',IfNoneMatch='*')
def bench(name):
    import io,resource
    import psutil
    def work(i):
        src=fetch('processed/s1/20261218-2048/inputs/seeded-inputs.zip')
        with zipfile.ZipFile(io.BytesIO(src)) as z:
            file=f'data/seeded/seeded_{i:02}/main.tf'
            source=z.read(file)
        obj=hcl2.loads(source.decode())
        return dict(file=file,resources=len(obj.get('resource',[])),sha256=hashlib.sha256(source).hexdigest())
    rows=[]
    for n in (1,2,4):
        with ThreadPoolExecutor(n) as pool:
            p=psutil.Process()
            cpu=time.process_time()
            start=time.perf_counter()
            data=list(pool.map(work,range(1,6)))
            t=time.perf_counter()-start
            rows.append(dict(workers=n,seconds=t,per_second=5/t,cpu_one_core_pct=100*(time.process_time()-cpu)/t,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,files=data))
    body=json.dumps(rows,indent=2).encode()
    save(name+'.json',body)
    (root/(name+'.json')).write_bytes(body)
    print([(r['workers'],round(r['seconds'],3)) for r in rows])
def verify(tag):
    assert re.fullmatch(r'coder(05|15)-[123]',tag)
    image=re.search(r'KICS = "(checkmarx/kics@sha256:[a-f0-9]{64})"',(root/'src/run_scanners.py').read_text())[1]
    folder=root/'checks'/tag
    data=folder/'input'
    raw=folder/'raw'
    raw.mkdir(parents=True,exist_ok=True)
    data.mkdir(exist_ok=True)
    def structural(b):
        v=hcl2.loads(b.decode()+'\n')
        return sorted((typ,k) for r in v.get('resource',[]) for typ,rs in r.items() for k in rs)
    checks={}
    with zipfile.ZipFile(tag+'.zip') as z:
        assert 0<len(z.namelist())<=30
        for key in z.namelist():
            assert re.fullmatch(r'seeded_\d\d/main.tf',key) and z.getinfo(key).file_size<24000
            mid=key.split('/')[0]
            content=z.read(key)
            (data/mid).mkdir(exist_ok=True)
            (data/key).write_bytes(content)
            try:
                now=structural(content)
                parsed=True
                intact=now==structural((root/'data/seeded'/key).read_bytes())
            except Exception:parsed=intact=False
            checks[mid]=dict(parsed=parsed,intact=intact,sha256=hashlib.sha256(content).hexdigest())
    env=dict(os.environ,AWS_EC2_METADATA_DISABLED='true',CHECKOV_SKIP_DOWNLOAD='true',LOG_LEVEL='ERROR')
    t=time.perf_counter()
    with (raw/'checkov.json').open('wb') as out:
        subprocess.run([sys.executable,'-m','checkov.main','-d','.','--framework','terraform','--skip-download','--compact','-o','json','--soft-fail'],cwd=data,stdout=out,env=env,check=True)
    subprocess.run(['sudo','-n','docker','run','--rm','--network','none','--cap-drop','ALL','--security-opt=no-new-privileges','--user',f'{os.getuid()}:{os.getgid()}','-v',f'{data}:/in:ro','-v',f'{raw}:/out',image,'scan','-p','/in','-t','Terraform','--report-formats','json','-o','/out','--output-name','kics','--ignore-on-exit','results','--disable-secrets','--no-progress'],stdout=subprocess.DEVNULL,check=True)
    elapsed=time.perf_counter()-t
    ck=json.loads((raw/'checkov.json').read_bytes())
    ki=json.loads((raw/'kics.json').read_bytes())
    findings=[]
    errors=[]
    for b in ck if isinstance(ck,list) else [ck]:
        errors.extend(str(e) for e in b['results'].get('parsing_errors',[]))
        for f in b['results']['failed_checks']:
            findings.append([f['file_path'].strip('/').split('/')[0],'checkov',f['check_id'],f['resource'],f['check_name']])
    for q in ki['queries']:
        for f in q['files']:
            findings.append([Path(f['file_name']).parent.name,'kics',q['query_id'],f.get('resource_type','')+'.'+str(f.get('resource_name','')),q['query_name']])
    report=dict(seconds=elapsed,checks=checks,findings=findings,parse_errors=errors,queries_failed=ki.get('queries_failed_to_execute',0),files_parsed=ki.get('files_parsed'),files_scanned=ki.get('files_scanned'))
    body=json.dumps(report,indent=1).encode()
    (root/(tag+'.json')).write_bytes(body)
    save(tag+'.json',body)
    print(tag,elapsed,len(findings),len(errors),report['queries_failed'])
if __name__=='__main__':
    if sys.argv[1]=='bench':bench('read-parse-'+str(int(time.time())))
    else:verify(sys.argv[1])
