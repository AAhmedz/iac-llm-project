"""Read cloud evidence for five real candidate IDs. Requires the project instance role."""
import os, json, boto3
s3=boto3.client('s3',region_name='eu-north-1')
b=os.environ['PROJECT_BUCKET']  # export PROJECT_BUCKET=<your bucket> first
def load(name):return json.loads(s3.get_object(Bucket=b,Key='results/phase2/'+name+'.json')['Body'].read())
print('Read-only EC2 demo. Showing the saved first-round parse and scanner counts.')
print('module     parse   resource IDs   checkov   kics')
v=load('coder15-1')
for m,x in sorted(v['checks'].items())[:5]:
    counts=[sum(f[0]==m and f[1]==tool for f in v['findings']) for tool in ('checkov','kics')]
    print(f"{m:11} {str(x['parsed']):7} {str(x['intact']):13} {counts[0]:5} {counts[1]:5}")
