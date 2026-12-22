#!/usr/bin/env bash
# Run in AWS CloudShell on the day of the discussion, before Laptop.ps1.
# Moves the scanner's SSH rule to the laptop's current public address (one /32 only).
#   bash allow-my-ip.sh 203.0.113.10            change the rule
#   bash allow-my-ip.sh 203.0.113.10 --dry-run  check permissions, change nothing
# Get the address on the laptop, on the network you will present from: https://checkip.amazonaws.com
set -euo pipefail
export AWS_DEFAULT_REGION=eu-north-1 AWS_PAGER=''
IP=${1:?usage: bash allow-my-ip.sh <laptop public IPv4> [--dry-run]}
DRY=${2:-}
[[ $IP =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || { echo "Not an IPv4 address: $IP"; exit 1; }
SG=$(aws ec2 describe-security-groups --filters Name=group-name,Values=iac-ec2-sg --query 'SecurityGroups[0].GroupId' --output text)
OLD=$(aws ec2 describe-security-groups --group-ids "$SG" --query 'SecurityGroups[0].IpPermissions[?FromPort==`22`].IpRanges[].CidrIp' --output text)
echo "Security group $SG, SSH now allowed from: ${OLD:-nobody}"
if [[ " $OLD " != *"$IP/32"* ]]; then
  aws ec2 authorize-security-group-ingress --group-id "$SG" --protocol tcp --port 22 --cidr "$IP/32" $DRY --query Return --output text || [[ -n $DRY ]]
fi
for c in $OLD; do
  [[ $c == "$IP/32" ]] || aws ec2 revoke-security-group-ingress --group-id "$SG" --protocol tcp --port 22 --cidr "$c" $DRY --query Return --output text || [[ -n $DRY ]]
done
echo "SSH allowed from: $(aws ec2 describe-security-groups --group-ids "$SG" --query 'SecurityGroups[0].IpPermissions[?FromPort==`22`].IpRanges[].CidrIp' --output text)"
