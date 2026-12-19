"""Read aggregate results at most once per second from the trial ALB, then exit."""
import sys, time, csv, re, datetime, requests
from collections import Counter
host,path=sys.argv[1:]
if not re.fullmatch(r'[A-Za-z0-9-]+\.eu-north-1\.elb\.amazonaws\.com',host):raise ValueError('Use the exact trial Stack Host output')
started=time.monotonic()
ready=None
hits=Counter()
s=requests.Session()
s.trust_env=False
with open(path,'x',newline='') as f:
    out=csv.writer(f)
    out.writerow(['utc','status','worker','valid','latency_ms'])
    while time.monotonic()-started<540:
        now=datetime.datetime.now(datetime.timezone.utc).isoformat()
        t=time.monotonic()
        worker=''
        valid=False
        try:
            resp=s.get('http://'+host+'/summary',timeout=4,allow_redirects=False,headers={'Connection':'close'})
            status=resp.status_code
            if status==200:
                d=resp.json()
                valid=(d['run']=='20261218-2048' and d['alerts']=={'checkov':1409,'kics':2344} and d['feedback_verified']=={'coder05':2,'coder15':15})
                worker=d['worker']
                if not valid or not re.fullmatch('[A-Za-z0-9.-]+',worker):raise ValueError('Wrong project response')
                if not ready:ready=t
                hits[worker]+=1
        except requests.RequestException as err:
            status=type(err).__name__
        out.writerow([now,status,worker,valid,round(1000*(time.monotonic()-t),2)])
        f.flush()
        if len(hits)>=2 and min(hits.values())>=8:break
        time.sleep(1 if ready else 5)
print(hits)
