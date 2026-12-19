#!/usr/bin/env bash
# Read-only checks in AWS CloudShell. Requires project access in eu-north-1.
set -euo pipefail
export AWS_DEFAULT_REGION=eu-north-1 AWS_PAGER=''
: "${INSTANCE_ID:?export INSTANCE_ID}" "${PROJECT_BUCKET:?export PROJECT_BUCKET}" "${ACCOUNT_ID:?export ACCOUNT_ID}" "${ALARM_NAME:?export ALARM_NAME}"
date -u
aws ec2 describe-instances --instance-ids "$INSTANCE_ID" --query 'Reservations[0].Instances[0].[InstanceId,InstanceType,State.Name,Placement.AvailabilityZone,VpcId,SecurityGroups[0].GroupName,IamInstanceProfile.Arn]' --output text
aws s3 ls s3://$PROJECT_BUCKET/
aws s3 ls s3://$PROJECT_BUCKET/results/phase2/
aws cloudwatch get-dashboard --dashboard-name IaC-TerraDS --query DashboardName --output text
aws cloudwatch describe-alarms --alarm-names "$ALARM_NAME" --query 'MetricAlarms[].[AlarmName,StateValue]' --output text
aws budgets describe-budget --account-id "$ACCOUNT_ID" --budget-name 'My Monthly Cost Budget' --query 'Budget.[BudgetName,BudgetLimit.Amount,CalculatedSpend.ActualSpend.Amount,BudgetLimit.Unit]' --output text
# Imported messages expire after seven days. The original S3 manifest is retained.
aws logs get-log-events --log-group-name /iac-llm/phase2 --log-stream-name import-20261218-2048 --start-from-head | jq -Mr '.events[].message|fromjson|[.started_utc,.dataset,.tool,.findings]|@tsv'
