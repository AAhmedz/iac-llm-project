from pathlib import Path
from itertools import combinations
import pandas as pd, json,random,hashlib
R=Path(__file__).resolve().parents[1]
out=R/'results'
def read(p):return json.loads(p.read_bytes())
def save(name,rows):
    pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False)
def main():
    data=pd.read_parquet(R/'scans/findings.parquet')
    labels=pd.read_csv(R/'data/seeded_labels.csv')
    truth=set(zip(labels.module_id,labels.defect_type))
    assert len(truth)==30 and labels.defect_type.nunique()==6
    types=set(labels.defect_type)
    real=set(pd.read_csv(R/'data/sample_index.csv').module_id)
    tools={t:set(zip(g.module_id,g.defect_type)) for t,g in data[data.defect_type.notna()].groupby('tool')}
    costs=[];quality=[];attempts=[];summ=[];agreements=[];sql=[]
    for m in ('coder05','coder15'):
        dest=out/m
        pred=set()
        files=list((dest/'detect').glob('*.json'))
        assert {f.stem for f in files}==real|set(labels.module_id),m
        bad=0
        for path in files:
            obj=read(path)
            try:
                result=set(json.loads(obj['text'])['defects'])
                assert result<=types
                pred.update((path.stem,k) for k in result)
            except Exception:bad+=1
        print(m,'invalid responses scored empty',bad)
        tools[m]=pred
        for path in sorted(dest.glob('*/*.json')):
            x=read(path)
            costs.append(dict(model=m,task=path.parent.name,id=path.stem,seconds=x['seconds'],prompt=x['tokens']['prompt_tokens'],output=x['tokens']['completion_tokens'],api_usd=x['api_usd'],finish=x['finish']))
        qs=read(dest/'sql_results.json')
        assert len(qs)==15
        sql.extend(dict(model=m,**q) for q in qs)
        rounds=[read(dest/f'verdicts{n}.json') for n in [1,2,3] if (dest/f'verdicts{n}.json').exists()]
        if not rounds:continue
        all_rows=[row for rr in rounds for row in rr]
        attempts.extend(all_rows)
        for policy,rows in [('One shot',rounds[0]),('Feedback',all_rows)]:
            final=list({x['module']:x for x in rows}.values())
            total=len(final)
            accepted=sum(r['verified'] for r in final)
            sec=sum(x['seconds'] for x in costs if x['model']==m and x['task'].startswith('round') and (policy=='Feedback' or x['task']=='round1'))
            scan=sum(read(dest/f'{m}-{n}.json')['seconds'] for n in range(1,(len(rounds) if policy=='Feedback' else 1)+1))
            summ.append(dict(model=m,policy=policy,attempts=len(rows),targets=total,parsed=sum(x['parsed'] for x in final),removed=sum(x['target_removed'] for x in final),both=sum(x['both_removed'] for x in final),verified=accepted,with_new=sum(x['new']>0 for x in final),target_rate=sum(x['target_removed'] for x in final)/total,verified_rate=accepted/total,new_rate=sum(x['new']>0 for x in final)/total,call_seconds=sec,scanner_seconds=scan,call_s_per_verified=sec/accepted if accepted else None,api_usd_per_verified=0 if accepted else None))
    for k,g in tools.items():
        a={(m,d) for m,d in g if m.startswith('seeded_')}
        tp=len(a&truth);fp=len(a-truth);fn=len(truth-a)
        quality.append(dict(tool=k,tp=tp,fp=fp,fn=fn,tn=180-tp-fp-fn,precision=tp/max(1,tp+fp),recall=tp/30,f1=2*tp/(2*tp+fp+fn)))
    for a,b in combinations(tools,2):
        left,right=({(m,d) for m,d in tools[v] if m in real} for v in [a,b])
        agreements.append(dict(left=a,right=b,shared=len(left&right),union=len(left|right),only_left=len(left-right),only_right=len(right-left),jaccard=len(left&right)/max(1,len(left|right)),agreement=1-len(left^right)/720))
    for name,rows in [('quality',quality),('agreement',agreements),('repair',summ),('attempts',attempts),('costs',costs),('sql',sql)]:save(name,rows)
    t=pd.read_csv(out/'timings.csv')
    assert len(t)==24 and t.groupby('percent').digest.nunique().max()==1
    means=t.groupby(['engine','cores','percent'],as_index=False).agg(seconds=('seconds','mean'),peak_mib=('peak_tree_mib','max'),rows=('rows','first'))
    means['speedup']=means.percent.map(means[means.engine=='pandas'].set_index('percent').seconds)/means.seconds
    means.to_csv(out/'scale.csv',index=False)
    review=[]
    rng=random.Random(42)
    for model in ('coder05','coder15'):
        seen=set()
        available=[a for a in attempts if a['model']==model]
        for policy in ['baseline','proposed']:
            group=[r for r in available if (r['round']==1)==(policy=='baseline')]
            rng.shuffle(group)
            take=0
            for a in group:
                path=out/model/('round'+str(a['round']))/a['module']/'main.tf'
                key=(a['module'],hashlib.sha256(path.read_bytes()).hexdigest())
                if key in seen:continue
                seen.add(key)
                i=len(review)
                review.append(dict(fix_id=f"{model}-{a['module']}-r{a['round']}",module=a['module'],target=a['issue'],policy=policy,original='data/seeded/'+a['module']+'/main.tf',candidate=path.relative_to(R).as_posix(),assigned='Ahmed Ashour' if i<13 else 'Youssef Elbanna' if i<26 else 'Kamal Mohamed',label='',reason=''))
                take+=1
                if take==10:break
    if len(review)==40 and not (out/'audit.csv').exists():save('audit',review)
    print('audit candidates',len(review))
    print(pd.DataFrame(quality))
    print(pd.DataFrame(summ).iloc[:,:10].to_string(index=False))
if __name__=='__main__':main()
