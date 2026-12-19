"""Recompute serving evidence from the client log and independent AWS responses."""
import json, csv, statistics, collections, math
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def get(name):
    return json.loads((R/'evidence'/f'trial-{name}.json').read_bytes())
a,m,c=map(get,('evidence','metrics','cleanup'))
assert a['stack']['status']=='CREATE_COMPLETE'
assert any('desired capacity from 1 to 2' in x[-1] and 'monitor alarm' in x[-1] for x in a['activities'])
assert m['initial']['EvaluationPeriods']==1 and m['adjusted']['EvaluationPeriods']==3
assert m['adjusted']['DatapointsToAlarm']==1 and m['adjusted']['Threshold']==10
assert json.loads(a['alarm'][0][-1])['newState']['stateValue']=='ALARM'
nodes={x[0] for x in m['instances'] if x[-1]=='InService'}
assert len(nodes)==2 and len({x[1] for x in m['instances']})==2
assert nodes=={t['Target']['Id'] for t in a['targets']['TargetHealthDescriptions'] if t['TargetHealth']['State']=='healthy'}
assert len(a['logs'])==4 and sum(json.loads(x['message'])['findings'] for x in a['logs'])==3753
removed={x[1] for x in c['events'] if x[2]=='DELETE_COMPLETE'}
assert set(json.loads((R/'cloud/iac-trial.json').read_bytes())['Resources'])|{a['stack']['name']} <= removed
assert {x[0] for x in c['instances'] if x[1]=='terminated'}==nodes
with (R/'evidence/alb-trial.csv').open() as f: rows=list(csv.DictReader(f))
ok=[r for r in rows if r['valid']=='True' and r['status']=='200']
hits=collections.Counter(r['worker'] for r in ok)
assert len(hits)==2 and len(ok)==274
warmup=rows.index(ok[0])
assert warmup==16 and len(rows)==len(ok)+warmup
times=sorted(float(r['latency_ms']) for r in ok)
out=dict(attempts=len(rows),before_ready=warmup,failures=dict(collections.Counter(x['status'] for x in rows[:warmup])),
         first_valid=ok[0]['utc'],validated=len(ok),by_worker=dict(hits),
         median_ms=statistics.median(times),p95_nearest_rank_ms=times[math.ceil(.95*len(times))-1],
         first_second_worker=next(r['utc'] for r in ok if r['worker']!=ok[0]['worker']),
         deleted=c['events'][0][0])
print(json.dumps(out,indent=2))
(R/'results/trial.json').write_text(json.dumps(out,indent=2)+'\n')
