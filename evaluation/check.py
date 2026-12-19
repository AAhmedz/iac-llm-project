"""Validate the frozen deliverables and guard against incomplete or mixed runs."""
import json,hashlib,csv
from pathlib import Path
import pandas as pd,pyarrow.parquet as pq
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n in ['real','seeded']:
    for row in (R/f'evidence/{n}-inputs.sha256').read_text().splitlines():
        h,p=row.split('  ',1)
        assert sha(R/p)==h,p
for p,meta in read(R/'tables.json').items():
    assert sha(R/p)==meta['sha256']
    assert pq.ParquetFile(R/p).metadata.num_rows==meta['rows']
for name,n in dict(resources=2497629,modules=394004,repositories=82749,findings=3753).items():
    clean=R/'results/clean'/name
    meta=read(clean.with_suffix('.json'))
    assert meta['before']==n and pq.ParquetFile(clean.with_suffix('.parquet')).metadata.num_rows==meta['after']
for m in ('coder05','coder15'):
    d=R/'results'/m
    assert len(list((d/'detect').glob('*.json')))==150
    assert len(read(d/'sql_results.json'))==15
    prev=None
    for i in (1,2,3):
        v=read(d/f'verdicts{i}.json')
        rep=read(d/f'{m}-{i}.json')
        assert rep['queries_failed']==0
        assert rep['files_scanned']==len(v)
        assert rep['files_parsed']>=sum(x['parsed'] for x in v)
        if prev is not None:assert {x['module'] for x in v}==prev
        prev={x['module'] for x in v if not x['verified']}
        for x in v:
            assert sha(d/('round'+str(i))/x['module']/'main.tf')==rep['checks'][x['module']]['sha256']
review=pd.read_csv(R/'results/audit.csv')
assert len(review)==40 and review.fix_id.is_unique
assert all((R/p).exists() for p in review.candidate)
for row in read(R/'results/ec2_read_parse.json'):
    assert all(sha(R/f['file'])==f['sha256'] for f in row['files'])
print('Verified inputs, scan artifacts, repair rounds, SQL result counts, review paths and EC2 samples.')
