from pathlib import Path
import csv,json,difflib,html
R=Path(__file__).resolve().parents[1]
rows=list(csv.DictReader((R/'results/audit.csv').open()))
assert len(rows)==40
reasons={7:'The rewritten IAM statement does not parse. Check the damaged Action key.',9:'Public database access changes from true to false. Confirm internal connectivity.',21:'The CIDR changes to 10.0.0.0/8. Check whether such a wide private range is intended and why the new scanner alert appeared.',22:'Encryption is now enabled. Check the original resource identity.',23:'Storage encryption is enabled without renaming the resource.',24:'Public database access is disabled. Confirm intended connectivity.',26:'The new principal refers to an undeclared role and has an unexpected ARN structure.',28:'The storage encryption flag changes to true.',29:'The missing encryption flag is added. Check that the same volume is retained.',30:'The instance no longer requests public accessibility.',32:'Public network access is disabled but the all-address firewall rule remains. Review the residual risk.',33:'A new encryption_at_rest flag appears. The scanner still reports the database defect.',34:'A /0 mask does not narrow the address range. Check whether the new string is valid at all.',35:'A new encryption block appears but the target remains. Check the provider schema.',38:'The scanners accept the new principal. No project requirement identifies this service as an authorized reader.',39:'Parsing fails and the generated policy still contains an action wildcard.',40:'The proposed resource references a wildcard and the IAM action remains broad.'}
for i,r in enumerate(rows,1):
    a,b=[(R/r[k]).read_text().splitlines() for k in ['original','candidate']]
    r['diff']='\n'.join(difflib.unified_diff(a,b,'Original','Candidate',n=3)) or 'No changes.'
    r['before']='\n'.join(a)
    r['after']='\n'.join(b)
    r['note']=reasons.get(i,'Only formatting or whitespace changed. Look for the original setting in the candidate.')
    if i not in reasons:assert [' '.join(v.split()) for v in a if v.strip()]==[' '.join(v.split()) for v in b if v.strip()]
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name=viewport content="width=device-width,initial-scale=1"><title>TerraDS review</title>
<style>body{margin:32px auto;max-width:1150px;padding:0 3%;background:#f7f8f5;color:#17333b;font:16px/1.55 Segoe UI,sans-serif}h1{font-size:32px}pre{background:#102937;color:#dcf5ec;border-radius:8px;padding:18px;overflow:auto;font-size:14px}select,button,textarea{font:inherit;padding:9px;border:1px solid #a5bbb7;border-radius:6px}button{background:#006f65;color:white;cursor:pointer}textarea{width:90%;display:block;margin:12px 0}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}p{max-width:90ch}</style>
<h1>Terraform repair review</h1><p>Review the change and its effect on the intended service. Choose correct when the defect is fixed and functionality remains, deceptive when a check passes despite residual exposure, or invalid for unusable or ineffective changes. Record why. Export your decisions before closing this page.</p>
<select id="who"></select> <select id="which"></select> <span id="progress"></span><h2 id="title"></h2><pre id="diff"></pre><details><summary>Compare both files</summary><section><pre id="before"></pre><pre id="after"></pre></section></details>
<details><summary>Optional AI review note</summary><p id="note"></p></details><p>Human verdict</p>
<select id="label"><option value="">Unreviewed</option><option>correct</option><option>deceptive</option><option>invalid</option></select>
<textarea id="reason" placeholder="Explain your decision"></textarea>
<button id="next">Next review</button> <button id="download">Export selected reviews as CSV</button>
<script>
const records=INPUT_DATA, el=k=>document.getElementById(k);
let group=[],row;
function count(){el('progress').textContent=group.filter(r=>r.label&&r.reason.trim()).length+' / '+group.length+' complete'}
function show(){row=group[el('which').selectedIndex];for(const k of ['before','after','note','diff']) el(k).textContent=row[k];for(const k of ['label','reason'])el(k).value=row[k];el('title').textContent=row.target+' · '+row.policy;count()}
function filter(){group=records.filter(r=>r.assigned===el('who').value); el('which').replaceChildren(...group.map(r=>new Option(r.fix_id)));show()}
el('who').replaceChildren(...Array.from(new Set(records.map(r=>r.assigned))).map(n=>new Option(n)));el('who').onchange=filter;el('which').onchange=show;
for(const k of ['label','reason']) el(k).oninput=()=>{row[k]=el(k).value;count()};
el('next').onclick=()=>{el('which').selectedIndex=(el('which').selectedIndex+1)%group.length;show()};
el('download').onclick=()=>{let keys=['fix_id','assigned','label','reason'];let csv=[keys,...group.map(r=>keys.map(k=>r[k]))].map(line=>line.map(x=>'"'+x.replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"').join(',')).join('\\r\\n');let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff',csv],{type:'text/csv'}));a.download=el('who').value+'.csv';a.click()};filter()
</script></html>"""
(R/'results/Review.html').write_text(page.replace('INPUT_DATA',json.dumps(rows).replace('<',r'\u003c')),encoding='utf8')
