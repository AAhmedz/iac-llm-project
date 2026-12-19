"""Map scanner checks to the six seeded defect types -> data/check_mapping.csv
Rule (fixed before any scan result was looked at): a check is mapped only if
failing it ASSERTS that defect. Hardening advice (customer-managed keys, missing
public-access block, logging, TLS ...) is not mapped."""
import csv, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

CHECKOV = {
 "public_bucket": "CKV_AWS_20 CKV_AWS_57 CKV_AWS_70 CKV_AWS_375 CKV2_AWS_43 CKV_AZURE_34 CKV_AZURE_59 CKV_AZURE_190 CKV2_AZURE_47 CKV_GCP_28",
 "wildcard_iam": "CKV_AWS_1 CKV_AWS_49 CKV_AWS_62 CKV_AWS_63 CKV2_AWS_40 CKV_AZURE_39",
 "open_ssh": "CKV_AWS_24 CKV_AWS_277 CKV_AZURE_10 CKV_GCP_2 CKV2_GCP_12",
 "unencrypted_database": "CKV_AWS_16 CKV_AWS_44 CKV_AWS_64 CKV_AWS_74 CKV_AWS_96 CKV_AWS_140 CKV_AWS_292 CKV2_AZURE_25",
 "unencrypted_disk": "CKV_AWS_3 CKV_AWS_8 CKV2_AWS_2 CKV_AZURE_2 CKV2_AZURE_14",
 "public_database": "CKV_AWS_17 CKV_AWS_87 CKV_AWS_102 CKV_AZURE_11 CKV_AZURE_48 CKV_AZURE_53 CKV_AZURE_68 CKV_AZURE_113 CKV2_AZURE_26 CKV_GCP_60",
}
# KICS queries by catalogue path. '?ssh' = mapped only if the finding names port 22 / SSH.
KICS = {
 "public_bucket": "aws/s3_bucket_acl_allows_read_or_write_to_all_users aws/s3_bucket_acl_allows_read_to_any_authenticated_user aws/s3_bucket_access_to_any_principal aws/s3_bucket_allows_get_action_from_all_principals aws/s3_bucket_allows_list_action_from_all_principals aws/s3_bucket_allows_put_action_from_all_principals aws/s3_bucket_allows_delete_action_from_all_principals azure/storage_container_is_publicly_accessible azure/public_storage_account gcp/cloud_storage_anonymous_or_publicly_accessible gcp/cloud_storage_bucket_is_publicly_accessible",
 "wildcard_iam": "aws/iam_policies_with_full_privileges aws/iam_role_with_full_privileges aws/iam_policy_grants_full_permissions aws/sso_policy_with_full_priveleges",
 "open_ssh": "aws/security_group_with_unrestricted_access_to_ssh azure/ssh_is_exposed_to_the_internet gcp/ssh_access_is_not_restricted aws/sensitive_port_is_exposed_to_entire_network?ssh azure/sensitive_port_is_exposed_to_entire_network?ssh",
 "unencrypted_database": "aws/aurora_with_disabled_at_rest_encryption aws/rds_database_cluster_not_encrypted aws/rds_storage_not_encrypted aws/db_instance_storage_not_encrypted aws/docdb_cluster_not_encrypted aws/neptune_database_cluster_encryption_disabled aws/redshift_not_encrypted azure/sql_database_without_data_encryption",
 "unencrypted_disk": "aws/ebs_volume_encryption_disabled aws/block_device_is_not_encrypted azure/encryption_on_managed_disk_disabled azure/disk_encryption_on_managed_disk_disabled",
 "public_database": "aws/rds_db_instance_publicly_accessible aws/redshift_publicly_accessible aws/neptune_cluster_instance_is_publicly_accessible aws/db_security_group_with_public_scope azure/sql_server_ingress_from_any_ip azure/unrestricted_sql_server_access azure/mssql_server_public_network_access_enabled azure/mysql_server_public_access_enabled azure/mariadb_public_network_access_enabled gcp/sql_db_instance_is_publicly_accessible",
}

def main():
    ck = {}
    for l in (ROOT / "docs/checkov_catalogue.txt").read_text(encoding="utf-8").splitlines():
        p = [x.strip() for x in l.split("|")]
        if len(p) > 6: ck[p[2]] = p[5]
    ki = {}
    for l in (ROOT / "docs/kics_catalogue.txt").read_text(encoding="utf-8").splitlines():
        if "\t" in l:
            j, p = l.rsplit("\t", 1); d = json.loads(j)
            ki[p[2:].removesuffix("/metadata.json")] = (d["id"], d["queryName"])
    rows = []
    for t, s in CHECKOV.items():
        for c in s.split():
            if c not in ck: print("not in catalogue, skipped:", c); continue
            rows.append(["checkov", c, ck[c], t, ""])
    for t, s in KICS.items():
        for c in s.split():
            path, _, cond = c.partition("?")
            if path not in ki: print("not in catalogue, skipped:", path); continue
            rows.append(["kics", *ki[path], t, cond])
    with open(ROOT / "data/check_mapping.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["tool", "check_id", "check_name", "defect_type", "condition"]); w.writerows(rows)
    print(len(rows), "mapped checks")
if __name__ == "__main__":
    main()
