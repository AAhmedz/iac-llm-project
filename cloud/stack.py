"""Generate a proposed temporary stack. This script makes no AWS calls."""
from pathlib import Path
import json
r={}
def ref(n):return {'Ref':n}
def sub(t):return {'Fn::Sub':t.replace('@{',chr(36)+'{')}
def att(n,k):return {'Fn::GetAtt':[n,k]}
def add(name,kind,**props):
    r[name]={'Type':'AWS::'+kind,'Properties':props}
    return ref(name)
params=dict(Vpc={'Type':'AWS::EC2::VPC::Id'},Subnets={'Type':'List<AWS::EC2::Subnet::Id>','Description':'Two private subnets in different AZs with S3 and Logs egress'},Client={'Type':'AWS::EC2::SecurityGroup::Id'},Bucket={'Type':'String'},Ami={'Type':'AWS::SSM::Parameter::Value<AWS::EC2::Image::Id>','Default':'/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64'})
def group(name,src,port):
    return add(name,'EC2::SecurityGroup',VpcId=ref('Vpc'),GroupDescription='Temporary '+name,SecurityGroupIngress=[dict(IpProtocol='tcp',FromPort=port,ToPort=port,SourceSecurityGroupId=src)])
front=group('Front',ref('Client'),80)
back=group('Back',front,8501)
logs=add('Logs','Logs::LogGroup',RetentionInDays=1)
def allow(a,b):return dict(Effect='Allow',Action=a,Resource=b)
pol=dict(Version='2012-10-17',Statement=[allow('s3:GetObject',sub('arn:aws:s3:::@{Bucket}/results/s1/20261218-2048/findings.csv')),allow(['logs:CreateLogStream','logs:PutLogEvents'],att('Logs','Arn'))])
reader=add('Reader','IAM::Role',AssumeRolePolicyDocument=dict(Version='2012-10-17',Statement=[dict(Effect='Allow',Action='sts:AssumeRole',Principal={'Service':'ec2.amazonaws.com'})]),Policies=[dict(PolicyName='ReadOneTable',PolicyDocument=pol)])
profile=add('Profile','IAM::InstanceProfile',Roles=[reader])
app="""
import http.server,csv,collections,json,subprocess,socket,time,threading
lock=threading.Lock()
calls=0
def log():
    global calls
    while True:
        time.sleep(30)
        with lock: count,calls=calls,0
        event=json.dumps([dict(timestamp=int(time.time()*1000),message='Completed requests in 30 seconds '+str(count))])
        subprocess.run(['aws','logs','put-log-events','--log-group-name','@{Logs}','--log-stream-name',socket.gethostname(),'--log-events',event])
class App(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        global calls
        if self.path not in ['/health','/summary']:return self.send_error(404)
        result={'status':'ok'}
        if self.path=='/summary':
            with open('data.csv') as f:result=dict(collections.Counter(r['tool'] for r in csv.DictReader(f)))
            with lock:calls+=1
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
threading.Thread(target=log,daemon=True).start()
http.server.ThreadingHTTPServer(('0.0.0.0',8501),App).serve_forever()
"""
compile(app,'serve.py','exec')
start="""#!/bin/bash
set -eu
export AWS_DEFAULT_REGION='@{AWS::Region}' AWS_MAX_ATTEMPTS=8
install -d -m 755 /opt/terra
cd /opt/terra
aws s3 cp 's3://@{Bucket}/results/s1/20261218-2048/findings.csv' data.csv
chmod 644 data.csv
aws logs create-log-stream --log-group-name '@{Logs}' --log-stream-name "$(hostname)"
cat > serve.py <<'PY'
"""+app+"""PY
chmod 644 serve.py
systemd-run --unit=terra --property=Restart=always --working-directory=/opt/terra --setenv=AWS_DEFAULT_REGION=@{AWS::Region} --uid=nobody /usr/bin/python3 /opt/terra/serve.py
"""
launch=add('Launch','EC2::LaunchTemplate',LaunchTemplateData=dict(ImageId=ref('Ami'),InstanceType='t3.micro',CreditSpecification={'CpuCredits':'standard'},IamInstanceProfile={'Arn':att('Profile','Arn')},MetadataOptions={'HttpTokens':'required'},SecurityGroupIds=[back],BlockDeviceMappings=[dict(DeviceName='/dev/xvda',Ebs=dict(VolumeType='gp3',VolumeSize=8,Encrypted=True,DeleteOnTermination=True))],UserData={'Fn::Base64':sub(start)}))
elb='ElasticLoadBalancingV2::'
lb=add('LB',elb+'LoadBalancer',Scheme='internal',Type='application',Subnets=ref('Subnets'),SecurityGroups=[front])
targets=add('Targets',elb+'TargetGroup',VpcId=ref('Vpc'),Protocol='HTTP',Port=8501,HealthCheckPath='/health',HealthCheckIntervalSeconds=15,HealthyThresholdCount=2)
listener=add('Listener',elb+'Listener',LoadBalancerArn=lb,Port=80,Protocol='HTTP',DefaultActions=[dict(Type='forward',TargetGroupArn=targets)])
asg=add('Workers','AutoScaling::AutoScalingGroup',LaunchTemplate={'LaunchTemplateId':launch,'Version':att('Launch','LatestVersionNumber')},VPCZoneIdentifier=ref('Subnets'),MinSize='1',DesiredCapacity='1',MaxSize='2',HealthCheckType='ELB',HealthCheckGracePeriod=240,TargetGroupARNs=[targets])
r['Workers']['DependsOn']='Listener'
add('Scale','AutoScaling::ScalingPolicy',AutoScalingGroupName=asg,PolicyType='TargetTrackingScaling',TargetTrackingConfiguration=dict(PredefinedMetricSpecification=dict(PredefinedMetricType='ALBRequestCountPerTarget',ResourceLabel=sub('@{LB.LoadBalancerFullName}/@{Targets.TargetGroupFullName}')),TargetValue=100))
add('Errors','CloudWatch::Alarm',Namespace='AWS/ApplicationELB',MetricName='HTTPCode_Target_5XX_Count',Dimensions=[dict(Name='LoadBalancer',Value=att('LB','LoadBalancerFullName'))],ComparisonOperator='GreaterThanOrEqualToThreshold',EvaluationPeriods=1,Threshold=1,Statistic='Sum',Period=60,TreatMissingData='notBreaching')
widgets=[dict(type='metric',x=i*12,y=0,width=12,height=6,properties=dict(region='@{AWS::Region}',period=300,stat=stat,title=metric,metrics=[['AWS/'+ns,metric,dim,v]])) for i,(ns,metric,dim,v,stat) in enumerate([('ApplicationELB','RequestCount','LoadBalancer','@{LB.LoadBalancerFullName}','Sum'),('EC2','CPUUtilization','AutoScalingGroupName','@{Workers}','Average')])]
add('Panel','CloudWatch::Dashboard',DashboardBody=sub(json.dumps(dict(widgets=widgets))))
stack=dict(AWSTemplateFormatVersion='2010-09-09',Parameters=params,Resources=r,Outputs={'InternalEndpoint':{'Value':sub('http://@{LB.DNSName}/summary')}})
Path(__file__).with_name('temporary.json').write_text(json.dumps(stack,indent=2))
