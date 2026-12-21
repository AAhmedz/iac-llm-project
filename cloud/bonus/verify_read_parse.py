"""Lambda (bonus C2): independently verify every EC2 read-and-parse result.

Trigger: S3 ObjectCreated on results/phase2/read-parse-*.json.
Work: re-downloads the same seeded inputs from S3, recomputes each file's
SHA-256, checks it against what the EC2 run reported for every thread count,
and writes a verdict to results/lambda/<run>-verified.json.
"""
import hashlib
import io
import json
import os
import urllib.parse
import zipfile

import boto3

s3 = boto3.client("s3")
INPUTS = os.environ.get("INPUTS_KEY", "processed/s1/20261218-2048/inputs/seeded-inputs.zip")
OUT_PREFIX = os.environ.get("OUT_PREFIX", "results/lambda/")


def handler(event, context):
    verdicts = []
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        runs = json.loads(s3.get_object(Bucket=bucket, Key=key)["Body"].read())
        with zipfile.ZipFile(io.BytesIO(s3.get_object(Bucket=bucket, Key=INPUTS)["Body"].read())) as z:
            truth = {}
            mismatches = []
            for run in runs:
                for f in run["files"]:
                    if f["file"] not in truth:
                        truth[f["file"]] = hashlib.sha256(z.read(f["file"])).hexdigest()
                    if f["sha256"] != truth[f["file"]]:
                        mismatches.append({"workers": run["workers"], "file": f["file"]})
        verdict = {
            "source": f"s3://{bucket}/{key}",
            "inputs": f"s3://{bucket}/{INPUTS}",
            "thread_counts": [r["workers"] for r in runs],
            "seconds": {str(r["workers"]): round(r["seconds"], 3) for r in runs},
            "files_checked": len(truth),
            "hashes_checked": sum(len(r["files"]) for r in runs),
            "mismatches": mismatches,
            "verified": not mismatches and len(truth) == 5,
            "request_id": context.aws_request_id,
        }
        name = key.rsplit("/", 1)[-1].removesuffix(".json")
        s3.put_object(
            Bucket=bucket,
            Key=f"{OUT_PREFIX}{name}-verified.json",
            Body=json.dumps(verdict, indent=2).encode(),
            ServerSideEncryption="AES256",
            ContentType="application/json",
        )
        print(json.dumps(verdict))
        verdicts.append(verdict)
    return {"verified": all(v["verified"] for v in verdicts), "count": len(verdicts)}
