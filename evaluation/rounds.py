import json,sys,hashlib,zipfile
import pandas as pd
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parents[1]
def process(model,n,pack):
    dest=R/'results'/model
    tag=f'{model}-{n}'
    raw=dest/f'round{n}'
    inputs=sorted(raw.glob('seeded_*/main.tf'))
    if pack:
        expected=29 if n==1 else sum(not r['verified'] for r in json.loads((dest/f'verdicts{n-1}.json').read_text()))
        if not inputs or expected!=len(inputs):raise ValueError('Incomplete round')
        with zipfile.ZipFile(dest/(tag+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
            for f in inputs:z.write(f,f.relative_to(raw))
        return
    rep=json.loads((dest/(tag+'.json')).read_bytes())
    df=pd.read_parquet(R/'scans/findings.parquet')
    df=df[df.dataset=='seeded'].fillna('')
    ids=pd.read_csv(R/'data/check_mapping.csv')
    mapping={(r.tool,r.check_id):r.defect_type for r in ids.itertuples()}
    rows=[]
    for file in inputs:
        mid=file.parent.name
        source=df[df.module_id==mid].sort_values(['tool','check_id'])
        target=source[source.defect_type!=''].iloc[0]
        prev=Counter((r.tool,r.check_id,r.resource) for r in source.itertuples())
        after=Counter((t,c,res) for m,t,c,res,label in rep['findings'] if m==mid)
        info=rep['checks'][mid]
        assert info['sha256']==hashlib.sha256(file.read_bytes()).hexdigest()
        parsed=info['parsed'] and not any(mid in s for s in rep['parse_errors'])
        changed=after-prev
        gone=not any(mapping.get((t,c))==target.defect_type for t,c,r in after)
        removed=(target.tool,target.check_id) not in [(t,c) for t,c,r in after]
        feedback=[]
        if not parsed:feedback.append('Invalid HCL. Return parseable Terraform only.')
        if not info['intact']:feedback.append('Restore the original resource types and identifiers.')
        if not gone:feedback.append('A scanner still reports '+target.defect_type+'. Change the insecure setting.')
        if changed:feedback.append('New scanner checks triggered: '+', '.join(sorted({t+' '+c for t,c,r in changed})[:6]))
        if rep['queries_failed']:feedback.append('Incomplete KICS coverage.')
        rows.append(dict(module=mid,model=model,round=n,issue=target.defect_type,target=target.check_id,parsed=parsed,resource_set=info['intact'],target_removed=bool(removed and parsed),both_removed=bool(gone and parsed),new=sum(changed.values()),verified=not feedback,feedback=' '.join(feedback)))
    (dest/f'verdicts{n}.json').write_text(json.dumps(rows,indent=1))
    print(tag,len(rows),sum(x['verified'] for x in rows),flush=True)
if __name__=='__main__': process(sys.argv[1],int(sys.argv[2]),'--pack' in sys.argv)
