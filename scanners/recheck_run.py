"""Compare normalized scanner observations and seeded scores with the EC2 run."""
from pathlib import Path
from collections import Counter
import pandas as pd
import csv, json, sys
home = Path(__file__).resolve().parent
actual = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else home
expected = home.parent/'original-run'
metadata = json.loads((expected/'evidence/manifest.json').read_bytes())
def counters(p):
    df = pd.read_parquet(p/'scans/findings.parquet').fillna('').astype(str)
    return Counter(df.itertuples(index=False, name=None))
target = counters(expected)
now = counters(actual)
if now != target:
    raise SystemExit(f"Findings changed. Missing {sum((target-now).values())}, extra {sum((now-target).values())}")
if not pd.read_csv(expected/'scans/seeded_scores.csv').equals(pd.read_csv(actual/'scans/seeded_scores.csv')):
    raise SystemExit('Seeded scores differ from the EC2 run.')
rows=[]
for old in metadata['scans']:
    tag=old['tool']+'_'+old['dataset']
    row=json.loads((actual/'evidence'/(tag+'.json')).read_bytes())
    rows.append(row)
    for key in ('dataset','tool','exit_code','files','findings','parse_errors','queries_failed_to_execute','files_parsed'):
        if row.get(key)!=old.get(key):
            raise SystemExit(f"{tag} changed for {key}. Reference {old.get(key)}, observed {row.get(key)}")
    if row.get('queries_failed_to_execute',0):
        print('Coverage warning for',tag,'with failed queries',row['queries_failed_to_execute'])
if actual != expected.resolve():
    with (actual/'scans/scan_times.csv').open('w', newline='') as f:
        c=csv.DictWriter(f,['dataset','tool','seconds','exit_code','files','findings','started_utc'],extrasaction='ignore')
        c.writeheader()
        c.writerows(rows)
print('Matched all',sum(now.values()),'normalized rows and all seeded scores.')
