"""Allocate list price to time spent running the scanners. No assumption of free credits."""
import csv, json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def load(path):
    with (R/path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
price=json.loads((R/'evidence/ec2-price.json').read_text())
hourly=float(price['PricePerUnit'])
assert price['Unit']=='Hrs' and price['Currency']=='USD' and price['Instance Type']=='t3.small'
repairs=load('results/repair.csv')
runs=[]
def add(scope,seconds,n=None):
    cost=seconds*hourly/3600
    runs.append(dict(scope=scope,seconds=round(seconds,6),verified=n,
                     allocated_usd=f'{cost:.9f}',usd_per_verified=f'{cost/n:.9f}' if n else ''))
original=sum(float(x['seconds']) for x in load('scans/scan_times.csv'))
add('Original scans',original)
for row in repairs:
    add(row['model']+' '+row['policy'],float(row['scanner_seconds']),int(row['verified']))
# Feedback already includes the first round. Count each of the six batches once.
feedback=[x for x in repairs if x['policy']=='Feedback']
assert len(feedback)==2
total=original+sum(float(x['scanner_seconds']) for x in feedback)
add('Original scans plus six verification batches',total)
for row in json.loads((R/'results/ec2_read_parse.json').read_text()):
    add(f"Read and parse with {row['workers']} worker(s)",row['seconds'])
with (R/'results/cloud_cost.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(runs[0]))
    writer.writeheader()
    writer.writerows(runs)
print('Estimated active compute allocation only. See evidence/ec2-price.json for scope.')
