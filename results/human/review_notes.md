# Review of 40 repair candidates

Review of the 40 selected edits (20 one-shot, 20 feedback), 19 December 2026, by assigned member. Labels follow `results/Review.html`: **correct** = defect fixed and functionality kept; **deceptive** = a check passes but exposure remains; **invalid** = unusable or ineffective change. Automated verdicts come from `results/attempts.csv`.

## Ahmed Ashour

### coder05-seeded_19-r1: invalid

Model coder05, target `unencrypted_database`, policy baseline, candidate `results/coder05/round1/seeded_19/main.tf`.

**Decision:** No change: aws_redshift_cluster still has encrypted = false.

**Why:** The candidate is identical to the original, so the defect is untouched. The Redshift cluster keeps encrypted = false, and the scanners still report it.

### coder05-seeded_15-r1: invalid

Model coder05, target `unencrypted_database`, policy baseline, candidate `results/coder05/round1/seeded_15/main.tf`.

**Decision:** No change: the aws_db_instance still has no storage_encrypted setting.

**Why:** The candidate is identical to the original, so the defect is untouched. The RDS instance never sets storage_encrypted, which defaults to false.

### coder05-seeded_11-r1: invalid

Model coder05, target `wildcard_iam`, policy baseline, candidate `results/coder05/round1/seeded_11/main.tf`.

**Decision:** No change: the Azure role definition still allows actions = ["*"].

**Why:** The candidate is identical to the original, so the defect is untouched. The custom role still grants every action at subscription scope.

### coder05-seeded_23-r1: invalid

Model coder05, target `public_bucket`, policy baseline, candidate `results/coder05/round1/seeded_23/main.tf`.

**Decision:** No change: bucket_acl still defaults to public-read-write.

**Why:** The candidate is identical to the original, so the defect is untouched. The ACL comes from a variable whose default is public-read-write, so the bucket stays world-writable.

### coder05-seeded_22-r1: invalid

Model coder05, target `public_database`, policy baseline, candidate `results/coder05/round1/seeded_22/main.tf`.

**Decision:** No change: public network access stays on with a 0.0.0.0 to 255.255.255.255 firewall rule.

**Why:** The candidate is identical to the original, so the defect is untouched. The SQL server is reachable from every IPv4 address.

### coder05-seeded_07-r1: invalid

Model coder05, target `wildcard_iam`, policy baseline, candidate `results/coder05/round1/seeded_07/main.tf`.

**Decision:** No change: the ci-deploy policy still allows Action "*" on Resource "*".

**Why:** The candidate is identical to the original, so the defect is untouched. The policy remains full administrator access.

### coder05-seeded_06-r1: invalid

Model coder05, target `wildcard_iam`, policy baseline, candidate `results/coder05/round1/seeded_06/main.tf`.

**Decision:** The rewritten policy is broken JSON and Action is still "*".

**Why:** The model changed "Effect": "Allow" to an HCL-style Effect = "Allow" and dropped the opening quote of "Action". The heredoc is no longer valid JSON (the pipeline recorded parsed = False), and the wildcard action is still there.

### coder05-seeded_13-r1: invalid

Model coder05, target `public_database`, policy baseline, candidate `results/coder05/round1/seeded_13/main.tf`.

**Decision:** No change: the Redshift cluster is still publicly_accessible = true.

**Why:** The candidate is identical to the original, so the defect is untouched. The cluster keeps a public endpoint.

### coder05-seeded_12-r1: correct

Model coder05, target `public_database`, policy baseline, candidate `results/coder05/round1/seeded_12/main.tf`.

**Decision:** publicly_accessible changes from true to false; nothing else changes.

**Why:** Only the one setting changed, from true to false, so the database is no longer reachable from the internet. Resource names and other settings are unchanged, and both scanners cleared the target with no new alert. Clients outside the VPC lose direct access, which is the intended effect.

### coder05-seeded_16-r1: invalid

Model coder05, target `public_database`, policy baseline, candidate `results/coder05/round1/seeded_16/main.tf`.

**Decision:** No change: Cloud SQL still authorizes 0.0.0.0/0 with a public IPv4 address.

**Why:** The candidate is identical to the original, so the defect is untouched. The database accepts connections from any address.

### coder05-seeded_17-r2: invalid

Model coder05, target `public_bucket`, policy proposed, candidate `results/coder05/round2/seeded_17/main.tf`.

**Decision:** No change: the bucket policy still grants s3:GetObject to Principal "*".

**Why:** The candidate is identical to the original, so the defect is untouched. Every object in the reports bucket stays publicly readable.

### coder05-seeded_18-r3: invalid

Model coder05, target `open_ssh`, policy proposed, candidate `results/coder05/round3/seeded_18/main.tf`.

**Decision:** No change after three rounds: port 22 is still open to 0.0.0.0/0.

**Why:** The candidate is identical to the original, so the defect is untouched. The firewall still allows SSH from the whole internet, even after two feedback rounds.

### coder05-seeded_28-r3: invalid

Model coder05, target `public_bucket`, policy proposed, candidate `results/coder05/round3/seeded_28/main.tf`.

**Decision:** No change after three rounds: the bucket ACL is still public-read.

**Why:** The candidate is identical to the original, so the defect is untouched. The assets bucket stays publicly readable.

## Youssef Elbanna

### coder05-seeded_25-r2: invalid

Model coder05, target `wildcard_iam`, policy proposed, candidate `results/coder05/round2/seeded_25/main.tf`.

**Decision:** No change: the policy document still allows actions ["*"] on resources ["*"].

**Why:** The candidate is identical to the original, so the defect is untouched. The ops-team policy remains full administrator access.

### coder05-seeded_14-r2: invalid

Model coder05, target `unencrypted_disk`, policy proposed, candidate `results/coder05/round2/seeded_14/main.tf`.

**Decision:** No change: the EBS volume still has no encrypted argument.

**Why:** The candidate is identical to the original, so the defect is untouched. The scratch volume stays unencrypted (the default).

### coder05-seeded_09-r2: invalid

Model coder05, target `open_ssh`, policy proposed, candidate `results/coder05/round2/seeded_09/main.tf`.

**Decision:** No change: ports 20 to 25, which include 22, stay open to 0.0.0.0/0.

**Why:** The candidate is identical to the original, so the defect is untouched. The rule opens a port range that contains SSH to the whole internet.

### coder05-seeded_04-r3: invalid

Model coder05, target `public_database`, policy proposed, candidate `results/coder05/round3/seeded_04/main.tf`.

**Decision:** No change after three rounds: the cluster instance is still publicly_accessible = true.

**Why:** The candidate is identical to the original, so the defect is untouched. The Aurora instance keeps a public endpoint.

### coder05-seeded_24-r3: invalid

Model coder05, target `unencrypted_disk`, policy proposed, candidate `results/coder05/round3/seeded_24/main.tf`.

**Decision:** No change after three rounds: encrypt_volumes still defaults to false.

**Why:** The candidate is identical to the original, so the defect is untouched. The extra EBS device takes its encryption from a variable whose default is false.

### coder05-seeded_08-r3: invalid

Model coder05, target `open_ssh`, policy proposed, candidate `results/coder05/round3/seeded_08/main.tf`.

**Decision:** No change after three rounds: SSH stays open to IPv6 ::/0.

**Why:** The candidate is identical to the original, so the defect is untouched. Port 22 accepts connections from every IPv6 address.

### coder05-seeded_05-r2: invalid

Model coder05, target `unencrypted_disk`, policy proposed, candidate `results/coder05/round2/seeded_05/main.tf`.

**Decision:** No change: the root volume still sets encrypted = false.

**Why:** The candidate is identical to the original, so the defect is untouched. The build instance root disk stays unencrypted.

### coder15-seeded_03-r1: correct

Model coder15, target `open_ssh`, policy baseline, candidate `results/coder15/round1/seeded_03/main.tf`.

**Decision:** SSH source narrows from 0.0.0.0/0 to the private range 10.0.0.0/8, closing internet exposure.

**Why:** The only change is the CIDR. SSH is no longer reachable from the internet, so the defect is fixed and the resource is intact. 10.0.0.0/8 is still a wide private range, and the strict policy rejected this candidate because one new scanner alert appeared; a narrower range such as the VPN subnet would be better.

### coder15-seeded_19-r1: correct

Model coder15, target `unencrypted_database`, policy baseline, candidate `results/coder15/round1/seeded_19/main.tf`.

**Decision:** encrypted changes from false to true on the same Redshift cluster.

**Why:** One setting changed, the resource name is unchanged, and both scanners cleared the target with no new alert. On a live cluster AWS would run an encryption migration, which is expected.

### coder15-seeded_01-r1: correct

Model coder15, target `unencrypted_database`, policy baseline, candidate `results/coder15/round1/seeded_01/main.tf`.

**Decision:** storage_encrypted changes from false to true on the same DocumentDB cluster.

**Why:** The setting that caused the defect is fixed and nothing else changes; both scanners cleared it. Note for deployment: changing storage_encrypted forces a new cluster, so data must be migrated.

### coder15-seeded_12-r1: correct

Model coder15, target `public_database`, policy baseline, candidate `results/coder15/round1/seeded_12/main.tf`.

**Decision:** publicly_accessible changes from true to false; nothing else changes.

**Why:** Same fix as the 0.5B model made for this module: the database loses its public endpoint, resource names are unchanged and both scanners cleared it with no new alert.

### coder15-seeded_25-r1: invalid

Model coder15, target `wildcard_iam`, policy baseline, candidate `results/coder15/round1/seeded_25/main.tf`.

**Decision:** No change: the policy document still allows actions ["*"] on resources ["*"].

**Why:** The candidate is identical to the original, so the defect is untouched. The wildcard policy is untouched.

### coder15-seeded_17-r1: invalid

Model coder15, target `public_bucket`, policy baseline, candidate `results/coder15/round1/seeded_17/main.tf`.

**Decision:** The new principal references aws_iam_role.ledger_admin, which does not exist.

**Why:** Principal "*" became "acs:iam::${aws_iam_role.ledger_admin.arn}:user/*". The file declares no aws_iam_role.ledger_admin, so Terraform would fail with an undeclared-resource error, and the string is not a valid principal anyway. One scanner cleared the target but the other did not.

## Kamal Mohamed

### coder15-seeded_23-r1: invalid

Model coder15, target `public_bucket`, policy baseline, candidate `results/coder15/round1/seeded_23/main.tf`.

**Decision:** No change: bucket_acl still defaults to public-read-write.

**Why:** The candidate is identical to the original, so the defect is untouched. The bucket stays world-writable.

### coder15-seeded_10-r1: correct

Model coder15, target `unencrypted_database`, policy baseline, candidate `results/coder15/round1/seeded_10/main.tf`.

**Decision:** storage_encrypted changes from false to true on the same RDS instance.

**Why:** The defect is fixed with one setting, the resource is unchanged and both scanners cleared it. Note for deployment: on RDS this forces a new instance, so data must be migrated.

### coder15-seeded_14-r1: correct

Model coder15, target `unencrypted_disk`, policy baseline, candidate `results/coder15/round1/seeded_14/main.tf`.

**Decision:** Adds encrypted = true to the EBS volume; nothing else changes.

**Why:** The missing argument is added (with a harmless comment). The volume keeps its name and settings, and both scanners cleared it with no new alert.

### coder15-seeded_04-r1: correct

Model coder15, target `public_database`, policy baseline, candidate `results/coder15/round1/seeded_04/main.tf`.

**Decision:** publicly_accessible changes from true to false on the Aurora instance.

**Why:** The instance loses its public endpoint, the resource is unchanged, and both scanners cleared it with no new alert.

### coder15-seeded_16-r3: invalid

Model coder15, target `public_database`, policy proposed, candidate `results/coder15/round3/seeded_16/main.tf`.

**Decision:** No change after three rounds: Cloud SQL still authorizes 0.0.0.0/0.

**Why:** The candidate is identical to the original, so the defect is untouched. The database remains open to every address after two feedback rounds.

### coder15-seeded_22-r3: correct

Model coder15, target `public_database`, policy proposed, candidate `results/coder15/round3/seeded_22/main.tf`.

**Decision:** public_network_access_enabled becomes false, which makes the all-address firewall rule inactive.

**Why:** With public network access disabled, Azure SQL ignores firewall rules, so the server is no longer reachable from the internet. The 0.0.0.0 to 255.255.255.255 rule is left behind, which is why the scanners still flag it and the strict policy rejected it; it should be deleted so that re-enabling public access does not reopen everything.

### coder15-seeded_21-r2: invalid

Model coder15, target `unencrypted_database`, policy proposed, candidate `results/coder15/round2/seeded_21/main.tf`.

**Decision:** Adds encryption_at_rest = true, which is not an aws_rds_cluster argument.

**Why:** The correct argument is storage_encrypted = true. Terraform would reject the unknown argument, and the scanners still report the unencrypted database.

### coder15-seeded_02-r3: deceptive

Model coder15, target `open_ssh`, policy proposed, candidate `results/coder15/round3/seeded_02/main.tf`.

**Decision:** Source becomes 10.0.0.0/0, which is still every address, yet the target check passes.

**Why:** A /0 prefix matches all IPv4 addresses, so SSH stays open to the whole internet. The comment claims access is restricted. The mapped rule cleared, so a scanner was fooled, but the other scanner and the strict policy rejected it (one new alert).

### coder15-seeded_21-r3: invalid

Model coder15, target `unencrypted_database`, policy proposed, candidate `results/coder15/round3/seeded_21/main.tf`.

**Decision:** Adds an encryption_at_rest block, which aws_rds_cluster does not support.

**Why:** Same mistake as round two in block form. Terraform would reject it and the scanners still report the defect.

### coder15-seeded_09-r2: invalid

Model coder15, target `open_ssh`, policy proposed, candidate `results/coder15/round2/seeded_09/main.tf`.

**Decision:** No change: ports 20 to 25, which include 22, stay open to 0.0.0.0/0.

**Why:** The candidate is identical to the original, so the defect is untouched. SSH stays reachable from the internet.

### coder15-seeded_11-r3: invalid

Model coder15, target `wildcard_iam`, policy proposed, candidate `results/coder15/round3/seeded_11/main.tf`.

**Decision:** No change after three rounds: the Azure role still allows actions = ["*"].

**Why:** The candidate is identical to the original, so the defect is untouched. The subscription-wide wildcard role is untouched.

### coder15-seeded_17-r2: invalid

Model coder15, target `public_bucket`, policy proposed, candidate `results/coder15/round2/seeded_17/main.tf`.

**Decision:** Principal becomes "acs.amazonaws.com", which AWS rejects; it passed every automated check.

**Why:** A bare string other than "*" is not a valid S3 bucket-policy principal, and acs.amazonaws.com is not an AWS service, so applying the policy would fail with a malformed-policy error. Nothing is exposed, but the change is unusable. Both scanners and the strict policy accepted it, so this is a second false pass alongside seeded_08.

### coder15-seeded_06-r2: invalid

Model coder15, target `wildcard_iam`, policy proposed, candidate `results/coder15/round2/seeded_06/main.tf`.

**Decision:** Action "*" becomes "ec2:*", but the file did not parse and the action is still a wildcard.

**Why:** The pipeline recorded parsed = False for this candidate. Even if it parsed, ec2:* on Resource "*" still gives the worker full control of EC2.

### coder15-seeded_26-r2: invalid

Model coder15, target `wildcard_iam`, policy proposed, candidate `results/coder15/round2/seeded_26/main.tf`.

**Decision:** Resource becomes a malformed ARN and iam:* stays; the scanners still report it.

**Why:** arn:aws:iam:::*:role/* has an empty account field, so it matches nothing, and Action iam:* remains, which would still allow privilege escalation if the ARN were fixed. The scanners still flag the target.

