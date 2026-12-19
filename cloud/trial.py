"""Build the short-lived, single-client serving trial using existing security groups."""
import csv,json,base64
from pathlib import Path
P=Path(__file__).resolve().parent
def rows(name):
    with (P.parent/name).open() as f: return list(csv.DictReader(f))
data={'run':'20261218-2048','alerts':{},'feedback_verified':{}}
for row in rows('scans/scan_times.csv'):
    k=row['tool']
    data['alerts'][k]=data['alerts'].get(k,0)+int(row['findings'])
for row in rows('results/repair.csv'):
    if row['policy']=='Feedback': data['feedback_verified'][row['model']]=int(row['verified'])
assert data['alerts']=={'kics':2344,'checkov':1409}
boot="""#!/bin/bash
set -eu
install -d -m 755 /opt/summary
cd /opt/summary
cat >server.py <<'APP'
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,socket
report=PAYLOAD
report['worker']=socket.gethostname()
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ('/health','/summary'):
            return self.send_error(404)
        body=json.dumps(report if self.path=='/summary' else {'ok':True}).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
ThreadingHTTPServer(('',8501),Handler).serve_forever()
APP
chmod 644 server.py
systemd-run --unit=summary --uid=nobody --property=Restart=on-failure /usr/bin/python3 /opt/summary/server.py
""".replace('PAYLOAD',repr(data))
compile(boot.split("<<'APP'\n")[1].split('\nAPP\n')[0],'server.py','exec')
resources={}
def add(name,typ,**props):
    resources[name]=dict(Type='AWS::'+typ,Properties=props)
    return {'Ref':name}
def attr(name,key):return {'Fn::GetAtt':[name,key]}
template=add('Template','EC2::LaunchTemplate',LaunchTemplateData=dict(
    ImageId={'Ref':'WorkerAmi'},InstanceType='t3.micro',
    CreditSpecification={'CpuCredits':'standard'},MetadataOptions={'HttpTokens':'required'},
    NetworkInterfaces=[dict(DeviceIndex=0,AssociatePublicIpAddress=False,Groups=[{'Ref':'WorkerSecurityGroup'}])],
    BlockDeviceMappings=[dict(DeviceName='/dev/xvda',Ebs=dict(VolumeType='gp3',VolumeSize=8,DeleteOnTermination=True,Encrypted=True))],
    UserData=base64.b64encode(boot.encode()).decode()))
prefix='ElasticLoadBalancingV2::'
lb=add('Balancer',prefix+'LoadBalancer',Type='application',Scheme='internet-facing',
       Subnets={'Ref':'PublicSubnets'},SecurityGroups=[{'Ref':'BalancerSecurityGroup'}])
tg=add('Targets',prefix+'TargetGroup',VpcId={'Ref':'Vpc'},Protocol='HTTP',Port=8501,
       HealthCheckPath='/health',HealthyThresholdCount=2,HealthCheckIntervalSeconds=10,HealthCheckTimeoutSeconds=5,
       TargetGroupAttributes=[dict(Key='deregistration_delay.timeout_seconds',Value='10')])
add('Listener',prefix+'Listener',LoadBalancerArn=lb,Protocol='HTTP',Port=80,DefaultActions=[dict(Type='forward',TargetGroupArn=tg)])
group=add('Pool','AutoScaling::AutoScalingGroup',MinSize='1',MaxSize='2',DesiredCapacity='1',DefaultInstanceWarmup=30,
          HealthCheckType='ELB',HealthCheckGracePeriod=180,TargetGroupARNs=[tg],
          VPCZoneIdentifier={'Ref':'PrivateSubnets'},
          LaunchTemplate=dict(LaunchTemplateId=template,Version=attr('Template','LatestVersionNumber')))
resources['Pool']['DependsOn']='Listener'
policy=add('ScaleOut','AutoScaling::ScalingPolicy',AutoScalingGroupName=group,PolicyType='StepScaling',
           AdjustmentType='ChangeInCapacity',StepAdjustments=[dict(MetricIntervalLowerBound=0,ScalingAdjustment=1)])
alarm=add('Requests','CloudWatch::Alarm',MetricName='RequestCount',Namespace='AWS/ApplicationELB',
          Dimensions=[dict(Name='LoadBalancer',Value=attr('Balancer','LoadBalancerFullName'))],
          EvaluationPeriods=1,Statistic='Sum',Period=60,ComparisonOperator='GreaterThanOrEqualToThreshold',
          Threshold=10,TreatMissingData='notBreaching',AlarmActions=[policy])
outputs=dict(Host=attr('Balancer','DNSName'),PoolName=group,Alarm=alarm,Group=tg)
# Account-specific IDs are parameters so the template can be published; the deployed run passed the project's own values.
params=dict(Vpc={'Type':'AWS::EC2::VPC::Id'},
    PublicSubnets={'Type':'List<AWS::EC2::Subnet::Id>','Description':'Two public subnets in different AZs for the load balancer'},
    PrivateSubnets={'Type':'List<AWS::EC2::Subnet::Id>','Description':'Two private subnets in different AZs for the workers'},
    BalancerSecurityGroup={'Type':'AWS::EC2::SecurityGroup::Id','Description':'Allows HTTP 80 from one approved client IP'},
    WorkerSecurityGroup={'Type':'AWS::EC2::SecurityGroup::Id','Description':'Allows 8501 from the balancer group only'},
    WorkerAmi={'Type':'AWS::SSM::Parameter::Value<AWS::EC2::Image::Id>','Default':'/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64'})
stack=dict(AWSTemplateFormatVersion='2010-09-09',Parameters=params,Resources=resources,
           Outputs={key:{'Value':val} for key,val in outputs.items()})
(P/'iac-trial.json').write_text(json.dumps(stack,indent=2)+'\n')
