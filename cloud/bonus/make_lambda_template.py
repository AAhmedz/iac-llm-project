"""Writes lambda-verify.yaml with verify_read_parse.py embedded inline. Makes no AWS calls."""
from pathlib import Path

here = Path(__file__).parent
code = (here / "verify_read_parse.py").read_text(encoding="utf-8")
body = "\n".join("          " + line if line else "" for line in code.splitlines())

template = f"""AWSTemplateFormatVersion: "2010-09-09"
Description: >-
  Bonus C2. Lambda that re-checks every EC2 read-and-parse result in S3.
  Its own IAM role (least privilege) and its own CloudWatch log group.

Parameters:
  Bucket:
    Type: String
    Description: The project bucket that receives the EC2 read-parse results
  InputsKey:
    Type: String
    Default: processed/s1/20261218-2048/inputs/seeded-inputs.zip

Resources:
  VerifyLogs:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: /aws/lambda/iac-verify-read-parse
      RetentionInDays: 7

  VerifyRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: iac-verify-read-parse-role
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal: {{ Service: lambda.amazonaws.com }}
            Action: sts:AssumeRole
      Policies:
        - PolicyName: verify-read-parse
          PolicyDocument:
            Version: "2012-10-17"
            Statement:
              - Sid: ReadBenchmarkResultsAndInputs
                Effect: Allow
                Action: s3:GetObject
                Resource:
                  - !Sub arn:aws:s3:::${{Bucket}}/results/phase2/read-parse-*
                  - !Sub arn:aws:s3:::${{Bucket}}/${{InputsKey}}
              - Sid: WriteVerdicts
                Effect: Allow
                Action: s3:PutObject
                Resource: !Sub arn:aws:s3:::${{Bucket}}/results/lambda/*
              - Sid: OwnLogsOnly
                Effect: Allow
                Action:
                  - logs:CreateLogStream
                  - logs:PutLogEvents
                Resource: !GetAtt VerifyLogs.Arn

  VerifyFunction:
    Type: AWS::Lambda::Function
    DependsOn: VerifyLogs
    Properties:
      FunctionName: iac-verify-read-parse
      Description: Recomputes SHA-256 of the seeded inputs and checks each EC2 read-parse run.
      Runtime: python3.12
      Handler: index.handler
      Role: !GetAtt VerifyRole.Arn
      Timeout: 30
      MemorySize: 256
      Environment:
        Variables:
          INPUTS_KEY: !Ref InputsKey
          OUT_PREFIX: results/lambda/
      Code:
        ZipFile: |
{body}

  AllowS3Invoke:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref VerifyFunction
      Action: lambda:InvokeFunction
      Principal: s3.amazonaws.com
      SourceArn: !Sub arn:aws:s3:::${{Bucket}}
      SourceAccount: !Ref AWS::AccountId

Outputs:
  FunctionArn:
    Value: !GetAtt VerifyFunction.Arn
  LogGroup:
    Value: !Ref VerifyLogs
"""
(here / "lambda-verify.yaml").write_text(template, encoding="utf-8", newline="\n")
print("wrote lambda-verify.yaml", len(code), "chars of code")
