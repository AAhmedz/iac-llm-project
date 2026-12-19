"""Publish this EC2 run to the project's existing private bucket and verify each read."""
import argparse,base64,csv,hashlib,json,os,subprocess,tempfile,zipfile
from pathlib import Path
import pyarrow.parquet as pq

parser=argparse.ArgumentParser()
parser.add_argument('--run', required=True)
parser.add_argument('--bucket',required=True)
args=parser.parse_args()
root=Path(__file__).resolve().parent
os.chdir(root)
if not args.run.replace('-','').isalnum():
    raise ValueError('Specify an alphanumeric run ID')
bucket=args.bucket
os.environ.update(AWS_PAGER='',AWS_DEFAULT_REGION='eu-north-1')
p='processed/s1/'+args.run+'/'
r='results/s1/'+args.run+'/'
report=[]
ev=Path('evidence')
sources=[Path(v) for v in json.load(open("tables.json"))]
times=[json.load(open(ev/f'{tool}_{d}.json')) for d in ('seeded','real') for tool in ('checkov','kics')]
assert all(row['exit_code']==0 for row in times)
for row in times:
    raw=Path("scans/raw")/(row['tool']+'_'+row['dataset']+'.json')
    assert hashlib.sha256(raw.read_bytes()).hexdigest()==row["sha256"]
with open('scans/scan_times.csv','w',newline='') as out:
    cols=['dataset','tool','seconds','exit_code','files','findings','started_utc']
    writer=csv.DictWriter(out,fieldnames=cols,extrasaction='ignore')
    writer.writeheader()
    writer.writerows(times)
with zipfile.ZipFile('seeded-inputs.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
    for f in sorted(Path('data/seeded').glob('*/*.tf')):
        z.write(f)
assert len(zipfile.ZipFile('seeded-inputs.zip').namelist())==30
def aws(*args):
    return subprocess.check_output(['aws',*args])
def put(file,key):
    data=Path(file)
    digest=hashlib.sha256(data.read_bytes()).digest()
    expected=base64.b64encode(digest).decode()
    dest=['--bucket',bucket,'--key',key]
    existing=json.loads(aws('s3api','list-objects-v2',*dest[:2],'--prefix',key,'--no-paginate','--output','json')).get('Contents',[])
    if key not in [f['Key'] for f in existing]:
        aws('s3api','put-object',*dest,'--body',str(data),'--if-none-match','*','--server-side-encryption','AES256','--checksum-sha256',expected)
    meta=json.loads(aws('s3api','head-object',*dest,'--checksum-mode','ENABLED','--output','json'))
    assert meta['ChecksumSHA256']==expected and meta['ContentLength']==data.stat().st_size and meta['ServerSideEncryption']=='AES256',key
    report.append(dict(key=key,bytes=meta['ContentLength'],encryption=meta['ServerSideEncryption'],sha256=digest.hex()))
    print('verified',key,flush=True)
for src in sources:
    put(src,p+src.as_posix())
for src in ('seeded-inputs.zip','sample-redacted.zip','redactions.json','tables.json'):
    put(src,p+'inputs/'+src)
for src in ('data/check_mapping.csv','data/seeded_labels.csv'):
    put(src,r+'evaluation/'+Path(src).name)
for src in ('scans/findings.parquet','scans/findings.csv','scans/scan_times.csv','scans/seeded_scores.csv'):
    put(src,r+Path(src).name)
for src in sorted(Path('scans/raw').glob('*.json')):
    put(src,r+'raw/'+src.name)
for src in sorted(ev.glob('*.sha256')):
    put(src,r+'evidence/'+src.name)
counts={}
with tempfile.TemporaryDirectory() as tmp:
    for key in [item['key'] for item in report if item['key'].endswith('.parquet')]:
        target=Path(tmp)/Path(key).name
        aws('s3api','get-object','--bucket',bucket,'--key',key,str(target))
        assert hashlib.sha256(target.read_bytes()).hexdigest()==next(item['sha256'] for item in report if item['key']==key)
        table='findings' if key.endswith('/findings.parquet') else Path(key).parent.name
        counts[table]=counts.get(table,0)+pq.ParquetFile(target).metadata.num_rows
        if table=='findings':
            frame=pq.read_table(target,columns=['dataset','tool']).to_pandas()
            for row in times:
                assert ((frame.dataset==row['dataset'])&(frame.tool==row['tool'])).sum()==row['findings']
assert counts==dict(repositories=82749,modules=394004,resources=2497629,findings=3753)
print('Counts from the S3 readback',counts,flush=True)
manifest=dict(run=args.run,bucket=bucket,region='eu-north-1',readback=counts,scans=times,objects=list(report))
(ev/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
put(ev/'manifest.json',r+'evidence/manifest.json')
print('TOTAL VERIFIED',len(report))
