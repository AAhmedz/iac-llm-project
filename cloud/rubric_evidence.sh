#!/usr/bin/env bash
# Read-only CloudShell checks for the CS489 rubric items that need console evidence (B2-B5).
# Nothing here changes AWS. Screenshot the output with the account name and date visible.
set -uo pipefail
export AWS_DEFAULT_REGION=eu-north-1 AWS_PAGER=''
: "${INSTANCE_ID:?export INSTANCE_ID=<scanner instance id>}" "${PROJECT_BUCKET:?export PROJECT_BUCKET=<bucket name>}"
date -u
echo '== B2 EC2: type, AMI, key pair, zone, EBS'
aws ec2 describe-instances --instance-ids "$INSTANCE_ID" --query 'Reservations[0].Instances[0].[InstanceType,ImageId,KeyName,Placement.AvailabilityZone,State.Name]' --output text
aws ec2 describe-volumes --filters Name=attachment.instance-id,Values="$INSTANCE_ID" --query 'Volumes[].[VolumeType,Size,Encrypted]' --output text
echo '== B3 S3: public access block, versioning, encryption, layout'
aws s3api get-public-access-block --bucket "$PROJECT_BUCKET" --output text || echo 'NO PUBLIC ACCESS BLOCK SET'
aws s3api get-bucket-versioning --bucket "$PROJECT_BUCKET" --output text || true
echo '(empty line above = versioning never enabled)'
aws s3api get-bucket-encryption --bucket "$PROJECT_BUCKET" --query 'ServerSideEncryptionConfiguration.Rules[].ApplyServerSideEncryptionByDefault.SSEAlgorithm' --output text
aws s3 ls "s3://$PROJECT_BUCKET/"
echo '== B4 IAM: one user per member, MFA, instance role'
for u in $(aws iam list-users --query 'Users[].UserName' --output text); do
  echo "$u MFA devices: $(aws iam list-mfa-devices --user-name "$u" --query 'length(MFADevices)' --output text)"
done
aws ec2 describe-instances --instance-ids "$INSTANCE_ID" --query 'Reservations[0].Instances[0].IamInstanceProfile.Arn' --output text
echo '== B5 VPC: subnets and routes (internet gateway or NAT)'
VPC=$(aws ec2 describe-instances --instance-ids "$INSTANCE_ID" --query 'Reservations[0].Instances[0].VpcId' --output text)
aws ec2 describe-subnets --filters Name=vpc-id,Values="$VPC" --query 'Subnets[].[SubnetId,AvailabilityZone,CidrBlock,MapPublicIpOnLaunch]' --output text
aws ec2 describe-route-tables --filters Name=vpc-id,Values="$VPC" --query 'RouteTables[].{table:RouteTableId,subnets:Associations[].SubnetId,routes:Routes[].[DestinationCidrBlock,GatewayId,NatGatewayId]}' --output json
aws ec2 describe-nat-gateways --filter Name=vpc-id,Values="$VPC" --query 'NatGateways[].[NatGatewayId,State]' --output text
echo '== Security group inbound rules of the scanner'
aws ec2 describe-instances --instance-ids "$INSTANCE_ID" --query 'Reservations[0].Instances[0].SecurityGroups[].GroupId' --output text | xargs -n1 -I{} aws ec2 describe-security-groups --group-ids {} --query 'SecurityGroups[].IpPermissions[].{proto:IpProtocol,from:FromPort,to:ToPort,cidrs:IpRanges[].CidrIp}' --output json
# After the demo, stop the scanner so it is not idle (rubric B2):
#   aws ec2 stop-instances --instance-ids "$INSTANCE_ID"
