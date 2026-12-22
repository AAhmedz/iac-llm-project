# iac-llm-project

We tested whether two local language models could find and repair Terraform misconfigurations. Checkov and KICS ran on AWS EC2. We compared the models on 30 labeled modules and measured agreement on 120 real TerraDS modules. The same project is submitted for CS489 Cloud Computing and CS455 Big Data Analytics (MSA University, December 2026).

Team: Ahmed Ashour, Youssef Elbanna, Kamal Mohamed, Zeyad Antably (Cloud), Yassin Hesahm (Big Data). Supervisor: Dr. Rabab Nabawy.

## Results

| Detector | F1 on labeled modules |
| --- | ---: |
| KICS | 0.947 |
| Checkov | 0.933 |
| Qwen2.5-Coder 1.5B | 0.341 |
| Qwen2.5-Coder 0.5B | 0.237 |

For the 1.5B model, 13 of 29 repairs passed automated checks on the first attempt. Scanner feedback raised that count to 15. One accepted edit (`seeded_08`) still contained conflicting port settings. A review of 40 selected edits judged 9 correct, 1 deceptive and 30 invalid; 7 of the 8 sampled edits that passed every automated check were truly correct. Every decision is explained in `results/human/review_notes.md`.

Big Data: we aggregated 2,497,629 TerraDS resource records. Two local Spark cores averaged 6.49 seconds and pandas 6.73 seconds on the full table (two runs each), a near tie. The 1.5B model's SQL matched 8 of 15 reference answers; the 0.5B model matched none.

AWS: Checkov and KICS ran on an EC2 t3.small in eu-north-1 and stored results in a private S3 bucket. In a separate CloudFormation trial an Application Load Balancer in two Availability Zones served a results summary, and a CloudWatch alarm scaled the Auto Scaling group from one worker to two. The trial stack was deleted after the test. An S3-triggered Lambda re-checks every benchmark result, and a CloudFormation template rebuilds the main stack (`cloud/bonus/`).

## Repository layout

| Folder | Contents |
| --- | --- |
| `src/` | Sample selection, labeled (seeded) module generation, scanner parsing and scoring |
| `scanners/` | EC2 scanner run: `run.sh` (setup and scan), `scan_ec2.py`, `publish_s1.py` (S3 upload with SHA-256 checks) |
| `llm/` | Prompts (`query.py`) and the model runner for detection, repair and SQL (`run.py`) |
| `evaluation/` | Scoring (`score.py`), integrity checks (`check.py`), repair rounds, human-review merge, cloud cost and trial verification |
| `spark/` | pandas versus PySpark benchmark (`bench.py`) |
| `dashboard/` | Streamlit dashboard with five views |
| `cloud/` | EC2 S3 benchmark and demo, CloudFormation trial template (`iac-trial.json`, built by `trial.py`), load client, read-only CloudShell checks, read-only team policy, SSH address helper |
| `cloud/bonus/` | Lambda verifier and main-stack CloudFormation template, with deploy commands |
| `data/` | 30 labeled modules (`seeded/`), labels, rule mapping and the index of the 120 real TerraDS modules |
| `scans/`, `results/` | Scanner findings, model replies and every result table used in the reports |
| `docs/` | Architecture diagram (`architecture-aws.png`), pipeline figure, TerraDS profile, sample and redaction notes |
| `evidence/` | Price snapshot, trial client log and AWS responses (account IDs replaced), input checksums, EC2 package freeze |

Not in the repository: the TerraDS Parquet tables (download from Zenodo, below), the 120 real modules as source files (`data/sample/`; the saved model requests in `results/coder05/detect` and `results/coder15/detect` quote their masked text), model weights, and console screenshots (in the reports' appendix). AWS account, bucket, instance, VPC, subnet and security-group IDs are replaced by parameters or environment variables.

## Setup

Python 3.11 (64-bit) and Java 17 for Spark.

```bash
python3.11 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Rerun each result

| Result | Command | Output |
| --- | --- | --- |
| Detection F1, repair funnel, agreement, SQL accuracy, cost per call | `python evaluation/score.py` | `results/quality.csv`, `repair.csv`, `agreement.csv`, `sql.csv`, `costs.csv`, `attempts.csv` |
| Cloud cost per verified fix | `python evaluation/cloud_cost.py` | `results/cloud_cost.csv` |
| Load-balancer trial counts (274 valid replies, scale-out) | `python evaluation/verify_trial.py` | `results/trial.json` |
| Spark versus pandas timings | `python spark/bench.py prepare`, then `python spark/bench.py 1`, `2`, `4` and `pandas`, then `python evaluation/score.py` | `results/timings.csv`, `results/scale.csv` |
| Short Spark demo | `python spark/bench.py demo` | timing printed |
| Dashboard | `streamlit run dashboard/app.py --server.address 127.0.0.1` | http://127.0.0.1:8501 |
| Integrity of TerraDS tables and inputs | `python evaluation/check.py` | needs `terrads/` and `data/sample/` |

`score.py` recomputes every table from the saved model replies and scanner findings in this repository; the numbers match the reports.

The Spark benchmark and dashboard need the TerraDS tables. Download the archive from https://doi.org/10.5281/zenodo.20339474 and place the three Parquet tables under `terrads/repositories`, `terrads/modules` and `terrads/resources` (`tables.json` lists the expected row counts and checksums).

### Models (optional, to regenerate replies)

llama.cpp b13468, Qwen2.5-Coder-Instruct Q4_K_M, temperature 0, seed 42, four slots per model. Weights: https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF and https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF.

```bash
llama-server -m 0.5.gguf -c 24576 -np 4 --port 8191 --host 127.0.0.1 --alias coder05
llama-server -m 1.5.gguf -c 24576 -np 4 --port 8192 --host 127.0.0.1 --alias coder15
python llm/run.py coder05 --workers 4 --port 8191 --tasks repair,sql,detect
python llm/run.py coder15 --workers 4 --port 8192 --tasks repair,sql,detect
```

Work in a copy: move `results/coder05` and `results/coder15` aside first, or cached replies are reused.

## AWS configuration

Region eu-north-1 (Stockholm).

| Service | Configuration |
| --- | --- |
| EC2 | t3.small, Amazon Linux 2023, encrypted 20 GiB gp3 volume, instance profile, SSH from one team IP |
| S3 | Private bucket with Block Public Access and versioning on; `raw/` (original TerraDS files), `processed/`, `results/`, `logs/` (exported CloudWatch logs); AES256 on every object; verification writes use `IfNoneMatch` so results are never overwritten |
| IAM | Instance role with access to the project prefixes only; a separate role for the Lambda; one IAM user per member with `cloud/team-readonly-policy.json`; no access keys |
| Lambda | `iac-verify-read-parse`, started by S3 for each new `results/phase2/read-parse-*.json` (`cloud/bonus/`) |
| CloudWatch | Dashboard, status alarm, logs kept seven days |
| ALB, Auto Scaling, CloudFormation | Trial only: `cloud/iac-trial.json`, two public subnets for the ALB, two private subnets for t3.micro workers, alarm at 10 requests per minute adds one worker |

### Scanner host (EC2)

`scanners/run.sh` is the EC2 setup and scan script (user data was not used; setup ran over SSH). It runs from a replay folder that holds `run.sh`, `scan_ec2.py`, `publish_s1.py`, `src/`, `data/`, the masked inputs and `evidence/` (checksums and `freeze.txt`):

```bash
bash run.sh                                          # checks input hashes, installs Python 3.11, Docker, Checkov, KICS; scans both sets
python publish_s1.py --run <run-id> --bucket <bucket> # uploads inputs and results to S3 and verifies each read
```

### Live demo (on the scanner host)

```bash
export PROJECT_BUCKET=<your bucket>
python cloud/check_batch.py bench  # reads five inputs from S3 at 1, 2 and 4 threads, writes a new result object
python cloud/demo.py               # shows five stored verification verdicts
```

If the laptop's public address changed, run `bash allow-my-ip.sh <address>` in CloudShell first. It moves the SSH rule to that one address.

### Repair verification rounds

```bash
python evaluation/rounds.py coder15 1 --pack     # on the workstation: pack candidates
python cloud/check_batch.py coder15-1            # on EC2: re-scan with Checkov and KICS
python evaluation/rounds.py coder15 1            # on the workstation: check hashes and verdicts
```

### Scaling trial (CloudFormation)

```bash
python cloud/trial.py   # rebuilds cloud/iac-trial.json
aws cloudformation deploy --stack-name iac-summary --template-file cloud/iac-trial.json \
  --parameter-overrides Vpc=<vpc> PublicSubnets=<subnet-a>,<subnet-b> PrivateSubnets=<subnet-c>,<subnet-d> \
  BalancerSecurityGroup=<sg> WorkerSecurityGroup=<sg>
python cloud/probe.py <ALB DNS name> alb-trial.csv
aws cloudformation delete-stack --stack-name iac-summary
```

The deployed run used the same template with the project's own IDs written in. The template has no expiry, so delete the stack after the test.

### Console evidence

`cloud/rubric_evidence.sh` (read-only, for CloudShell) prints the instance type, AMI, key pair, EBS settings, S3 public-access block, versioning and encryption, IAM users with MFA, subnets and routes, and security-group rules. `cloud/monitor.sh` prints the dashboard, alarm, budget and log events.

## Human review

Open `results/Review.html`, pick your name, label each of your cases (correct, deceptive or invalid) with a reason and export the CSV. Then:

```bash
python evaluation/merge_reviews.py "reviews/Ahmed Ashour.csv" "reviews/Youssef Elbanna.csv" "reviews/Kamal Mohamed.csv"
```

## References

TerraDS (doi:10.5281/zenodo.20339474), Checkov 3.4.15, KICS 2.2.3, Qwen2.5-Coder-Instruct, TerraProbe (arXiv:2606.26590), TerraRepair (arXiv:2607.11390), IaC-Guard-V (arXiv:2609.28488).

All Terraform in this repository is untrusted input for static analysis. Never deploy the samples or the proposed repairs.
