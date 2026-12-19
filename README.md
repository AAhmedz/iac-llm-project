# iac-llm-project

We tested whether two local language models could find and repair Terraform misconfigurations. Checkov and KICS ran on AWS EC2. We compared the models on 30 labeled modules and measured agreement on 120 real TerraDS modules.

## Detection and repair

| Detector | F1 on labeled modules |
| --- | ---: |
| KICS | 0.947 |
| Checkov | 0.933 |
| Qwen2.5-Coder 1.5B | 0.341 |
| Qwen2.5-Coder 0.5B | 0.237 |

For the 1.5B model, 13 of 29 repairs passed automated checks on the first attempt. Scanner feedback raised that count to 15. One accepted edit still contained conflicting port settings. Human review of 40 selected edits remains pending.

## Big Data

We aggregated 2,497,629 TerraDS resource records. Two local Spark cores averaged 6.49 seconds and pandas averaged 6.73 seconds across two runs each. The Streamlit dashboard shows findings, repair attempts, SQL answers and scaling measurements.

## AWS

The scanner stored results in S3. CloudWatch recorded four scan summaries covering 3,753 alerts. In a separate test, an Application Load Balancer routed requests to a results service that scaled automatically from one EC2 instance to two across two Availability Zones. The client recorded 16 failed attempts during startup and 274 valid responses after readiness. We removed the temporary stack after the test.

This repository contains the project structure and progress summary. The implementation, datasets and AWS evidence remain private.
