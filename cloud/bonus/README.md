# Bonus work: Lambda (C2) and CloudFormation (C3)

Both stacks were deployed in eu-north-1 on 21 December 2026 from AWS CloudShell.

## C2: Lambda that verifies every EC2 benchmark result

| File | Purpose |
|---|---|
| `verify_read_parse.py` | Function code. Re-downloads the seeded inputs from S3, recomputes each SHA-256 and compares it with what the EC2 run reported at 1, 2 and 4 threads. Writes `results/lambda/<run>-verified.json` and logs the verdict. |
| `lambda-verify.yaml` | Stack `iac-lambda-verify`: the function `iac-verify-read-parse` (Python 3.12), its own role `iac-verify-read-parse-role`, its own log group `/aws/lambda/iac-verify-read-parse` (7-day retention) and the S3 invoke permission. |
| `make_lambda_template.py` | Rebuilds `lambda-verify.yaml` after a code change. |

Least privilege: the role can read only `results/phase2/read-parse-*` and the seeded-inputs zip, write only `results/lambda/*`, and write only to its own log group.

Deploy and wire the trigger:

```bash
BUCKET=<your project bucket>
aws cloudformation create-stack --stack-name iac-lambda-verify \
  --template-body file://lambda-verify.yaml --capabilities CAPABILITY_NAMED_IAM \
  --parameters ParameterKey=Bucket,ParameterValue=$BUCKET
aws cloudformation wait stack-create-complete --stack-name iac-lambda-verify
ARN=$(aws lambda get-function --function-name iac-verify-read-parse --query Configuration.FunctionArn --output text)
aws s3api put-bucket-notification-configuration --bucket $BUCKET --notification-configuration \
  '{"LambdaFunctionConfigurations":[{"Id":"verify-read-parse","LambdaFunctionArn":"'"$ARN"'","Events":["s3:ObjectCreated:*"],
    "Filter":{"Key":{"FilterRules":[{"Name":"prefix","Value":"results/phase2/read-parse-"},{"Name":"suffix","Value":".json"}]}}}]}'
```

Check it: run `python check_batch.py bench` on EC2 (or `Laptop.ps1`), then

```bash
aws s3 ls s3://$BUCKET/results/lambda/
aws logs tail /aws/lambda/iac-verify-read-parse --since 10m
```

First run: all six existing `read-parse-*.json` results were checked; each returned `verified: true` (5 files, 15 hashes, no mismatches). One invocation took 182 ms and 93 MB. Those six were invoked by hand.

Trigger test on 22 December: `check_batch.py bench` wrote a new result at 18:24:27 UTC and S3 started the function, which wrote `verified: true` at 18:24:29.

## C3: CloudFormation template for the main stack

`main-stack.yaml` (stack `iac-main-stack`) creates:

- VPC 10.20.0.0/16 with a public and a private subnet in each of two Availability Zones
- Internet gateway and a public route table (0.0.0.0/0 to the gateway)
- Private route table with no internet route; an S3 gateway endpoint gives both route tables private access to S3 without a NAT gateway
- Security group allowing SSH only from the `SshCidr` parameter (one /32 address)
- EC2 scanner (t3.small, Amazon Linux 2023, encrypted 20 GiB gp3, IMDSv2 required) whose user data installs Checkov 3.4.15 and KICS 2.2.3
- IAM role and instance profile limited to the raw/, processed/, results/ and logs/ prefixes
- S3 bucket `iac-llm-main-<account>-<region>`: Block Public Access on, AES256, versioning, HTTPS-only policy, old versions expire after 30 days, logs/ moves to Standard-IA after 30 days

```bash
aws cloudformation create-stack --stack-name iac-main-stack --template-body file://main-stack.yaml \
  --capabilities CAPABILITY_IAM --parameters ParameterKey=SshCidr,ParameterValue=<your-ip>/32
```

Stop the scanner when idle: `aws ec2 stop-instances --instance-ids <ScannerInstance output>`.
Remove everything: empty the bucket, then `aws cloudformation delete-stack --stack-name iac-main-stack`.
