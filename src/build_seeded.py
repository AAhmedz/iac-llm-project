"""Build the 30 seeded Terraform modules (6 defect types x 5) and labels.csv.

Each module = one planted defect + one secure decoy of a DIFFERENT defect type.
A trailing '#@@' marks the defect line; it is stripped before writing, and the
line number goes to the labels file. Module numbers are shuffled (seed 42) so
neither the folder name nor the order reveals the defect.
"""
import csv, random, shutil
from pathlib import Path

SEED = 42
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "seeded"

# ---------- secure decoys ----------
D_S3 = '''
resource "aws_s3_bucket" "archive" {
  bucket = "acme-archive-data"
}

resource "aws_s3_bucket_public_access_block" "archive" {
  bucket                  = aws_s3_bucket.archive.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
'''
D_IAM = '''
resource "aws_iam_policy" "reader" {
  name = "orders-reader"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["dynamodb:GetItem", "dynamodb:Query"]
      Resource = "arn:aws:dynamodb:eu-west-1:111122223333:table/orders"
    }]
  })
}
'''
D_SSH = '''
resource "aws_security_group" "bastion" {
  name        = "bastion"
  description = "SSH from the office VPN"
  vpc_id      = "vpc-0a1b2c3d4e5f67890"

  ingress {
    description = "SSH from VPN"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["10.20.0.0/24"]
  }
}
'''
D_DB = '''
resource "aws_db_instance" "ledger" {
  identifier                  = "ledger"
  engine                      = "postgres"
  instance_class              = "db.t3.medium"
  allocated_storage           = 50
  username                    = "ledger_admin"
  manage_master_user_password = true
  storage_encrypted           = true
  publicly_accessible         = false
}
'''
D_DISK = '''
resource "aws_ebs_volume" "logs" {
  availability_zone = "eu-west-1a"
  size              = 40
  encrypted         = true
}
'''
D_GFW = '''
resource "google_compute_firewall" "admin" {
  name          = "allow-admin"
  network       = "corp-vpc"
  source_ranges = ["10.10.0.0/16"]

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }
}
'''
D_GCS = '''
resource "google_storage_bucket" "backups" {
  name                        = "acme-backups"
  location                    = "EU"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
}
'''
D_AZNSG = '''
resource "azurerm_network_security_rule" "admin" {
  name                        = "admin-ssh"
  priority                    = 200
  direction                   = "Inbound"
  access                      = "Allow"
  protocol                    = "Tcp"
  source_port_range           = "*"
  destination_port_range      = "22"
  source_address_prefix       = "10.30.0.0/24"
  destination_address_prefix  = "*"
  resource_group_name         = "rg-core"
  network_security_group_name = "nsg-core"
}
'''
D_AZST = '''
resource "azurerm_storage_account" "audit" {
  name                            = "acmeauditstore"
  resource_group_name             = "rg-core"
  location                        = "westeurope"
  account_tier                    = "Standard"
  account_replication_type        = "GRS"
  allow_nested_items_to_be_public = false
}

resource "azurerm_storage_container" "audit" {
  name                  = "audit"
  storage_account_name  = azurerm_storage_account.audit.name
  container_access_type = "private"
}
'''

# ---------- (defect type, variant, defective resource, code, decoy, decoy type) ----------
M = []
def add(t, variant, resource, code, decoy, decoy_type):
    assert t != decoy_type
    M.append((t, variant, resource, code, decoy, decoy_type))

T = "public_bucket"
add(T, "S3 ACL public-read", "aws_s3_bucket_acl.assets", '''
resource "aws_s3_bucket" "assets" {
  bucket = "acme-web-assets"
}

resource "aws_s3_bucket_acl" "assets" {
  bucket = aws_s3_bucket.assets.id
  acl    = "public-read" #@@
}
''', D_DISK, "unencrypted_disk")
add(T, "S3 bucket policy with Principal *", "aws_s3_bucket_policy.reports", '''
resource "aws_s3_bucket" "reports" {
  bucket = "acme-monthly-reports"
}

resource "aws_s3_bucket_policy" "reports" {
  bucket = aws_s3_bucket.reports.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = "*" #@@
      Action    = "s3:GetObject"
      Resource  = "${aws_s3_bucket.reports.arn}/*"
    }]
  })
}
''', D_DB, "unencrypted_database")
add(T, "GCS bucket granted to allUsers", "google_storage_bucket_iam_member.viewer", '''
resource "google_storage_bucket" "exports" {
  name                        = "acme-exports"
  location                    = "EU"
  uniform_bucket_level_access = true
}

resource "google_storage_bucket_iam_member" "viewer" {
  bucket = google_storage_bucket.exports.name
  role   = "roles/storage.objectViewer"
  member = "allUsers" #@@
}
''', D_GFW, "open_ssh")
add(T, "Azure container with blob access", "azurerm_storage_container.media", '''
resource "azurerm_storage_account" "media" {
  name                            = "acmemediastore"
  resource_group_name             = "rg-media"
  location                        = "westeurope"
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  allow_nested_items_to_be_public = true
}

resource "azurerm_storage_container" "media" {
  name                  = "media"
  storage_account_name  = azurerm_storage_account.media.name
  container_access_type = "blob" #@@
}
''', D_AZNSG, "open_ssh")
add(T, "S3 ACL set through a variable default", "aws_s3_bucket_acl.uploads", '''
variable "bucket_acl" {
  type    = string
  default = "public-read-write"
}

resource "aws_s3_bucket" "uploads" {
  bucket = "acme-user-uploads"
}

resource "aws_s3_bucket_acl" "uploads" {
  bucket = aws_s3_bucket.uploads.id
  acl    = var.bucket_acl #@@
}
''', D_IAM, "wildcard_iam")

T = "wildcard_iam"
add(T, "Managed policy, jsonencode, *:*", "aws_iam_policy.deploy", '''
resource "aws_iam_policy" "deploy" {
  name = "ci-deploy"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "*" #@@
      Resource = "*"
    }]
  })
}
''', D_S3, "public_bucket")
add(T, "Role inline policy, heredoc, *:*", "aws_iam_role_policy.worker", '''
resource "aws_iam_role" "worker" {
  name = "batch-worker"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "worker" {
  name   = "batch-worker"
  role   = aws_iam_role.worker.id
  policy = <<POLICY
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["*"], #@@
      "Resource": ["*"]
    }
  ]
}
POLICY
}
''', D_SSH, "open_ssh")
add(T, "Policy document data source, *:*", "data.aws_iam_policy_document.ops", '''
data "aws_iam_policy_document" "ops" {
  statement {
    effect    = "Allow"
    actions   = ["*"] #@@
    resources = ["*"]
  }
}

resource "aws_iam_policy" "ops" {
  name   = "ops-team"
  policy = data.aws_iam_policy_document.ops.json
}
''', D_DB, "unencrypted_database")
add(T, "User policy with iam:* on *", "aws_iam_user_policy.helpdesk", '''
resource "aws_iam_user" "helpdesk" {
  name = "helpdesk"
}

resource "aws_iam_user_policy" "helpdesk" {
  name = "helpdesk"
  user = aws_iam_user.helpdesk.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["iam:*"] #@@
      Resource = "*"
    }]
  })
}
''', D_DISK, "unencrypted_disk")
add(T, "Azure custom role with actions *", "azurerm_role_definition.platform", '''
data "azurerm_subscription" "current" {}

resource "azurerm_role_definition" "platform" {
  name  = "platform-operator"
  scope = data.azurerm_subscription.current.id

  permissions {
    actions     = ["*"] #@@
    not_actions = []
  }

  assignable_scopes = [data.azurerm_subscription.current.id]
}
''', D_AZST, "public_bucket")

T = "open_ssh"
add(T, "Inline security group ingress", "aws_security_group.app", '''
resource "aws_security_group" "app" {
  name        = "app"
  description = "Application servers"
  vpc_id      = "vpc-0a1b2c3d4e5f67890"

  ingress {
    description = "Remote access"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"] #@@
  }
}
''', D_DB, "unencrypted_database")
add(T, "Port range that includes 22", "aws_security_group_rule.transfer", '''
resource "aws_security_group" "transfer" {
  name        = "transfer"
  description = "File transfer hosts"
  vpc_id      = "vpc-0a1b2c3d4e5f67890"
}

resource "aws_security_group_rule" "transfer" {
  type              = "ingress"
  description       = "File transfer"
  from_port         = 20
  to_port           = 25
  protocol          = "tcp"
  cidr_blocks       = ["0.0.0.0/0"] #@@
  security_group_id = aws_security_group.transfer.id
}
''', D_S3, "public_bucket")
add(T, "IPv6-only world access", "aws_vpc_security_group_ingress_rule.nodes", '''
resource "aws_security_group" "nodes" {
  name        = "nodes"
  description = "Cluster nodes"
  vpc_id      = "vpc-0a1b2c3d4e5f67890"
}

resource "aws_vpc_security_group_ingress_rule" "nodes" {
  security_group_id = aws_security_group.nodes.id
  description       = "Node access"
  from_port         = 22
  to_port           = 22
  ip_protocol       = "tcp"
  cidr_ipv6         = "::/0" #@@
}
''', D_IAM, "wildcard_iam")
add(T, "GCP firewall", "google_compute_firewall.workers", '''
resource "google_compute_firewall" "workers" {
  name          = "allow-workers"
  network       = "corp-vpc"
  source_ranges = ["0.0.0.0/0"] #@@

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }
}
''', D_GCS, "public_bucket")
add(T, "Azure NSG rule", "azurerm_network_security_rule.jump", '''
resource "azurerm_network_security_rule" "jump" {
  name                        = "jump-host"
  priority                    = 100
  direction                   = "Inbound"
  access                      = "Allow"
  protocol                    = "Tcp"
  source_port_range           = "*"
  destination_port_range      = "22"
  source_address_prefix       = "*" #@@
  destination_address_prefix  = "*"
  resource_group_name         = "rg-jump"
  network_security_group_name = "nsg-jump"
}
''', D_AZST, "public_bucket")

T = "unencrypted_database"
add(T, "RDS instance, explicit false", "aws_db_instance.orders", '''
resource "aws_db_instance" "orders" {
  identifier                  = "orders"
  engine                      = "mysql"
  instance_class              = "db.t3.medium"
  allocated_storage           = 100
  username                    = "orders_admin"
  manage_master_user_password = true
  publicly_accessible         = false
  storage_encrypted           = false #@@
}
''', D_S3, "public_bucket")
add(T, "RDS instance, attribute missing", "aws_db_instance.crm", '''
resource "aws_db_instance" "crm" { #@@
  identifier                  = "crm"
  engine                      = "postgres"
  instance_class              = "db.t3.large"
  allocated_storage           = 200
  username                    = "crm_admin"
  manage_master_user_password = true
  publicly_accessible         = false
}
''', D_IAM, "wildcard_iam")
add(T, "Aurora cluster, attribute missing", "aws_rds_cluster.billing", '''
resource "aws_rds_cluster" "billing" { #@@
  cluster_identifier          = "billing"
  engine                      = "aurora-postgresql"
  database_name               = "billing"
  master_username             = "billing_admin"
  manage_master_user_password = true
}
''', D_SSH, "open_ssh")
add(T, "Redshift cluster, explicit false", "aws_redshift_cluster.warehouse", '''
resource "aws_redshift_cluster" "warehouse" {
  cluster_identifier     = "warehouse"
  database_name          = "analytics"
  master_username        = "warehouse_admin"
  manage_master_password = true
  node_type              = "ra3.xlplus"
  cluster_type           = "single-node"
  publicly_accessible    = false
  encrypted              = false #@@
}
''', D_DISK, "unencrypted_disk")
add(T, "DocumentDB cluster, explicit false", "aws_docdb_cluster.catalog", '''
resource "aws_docdb_cluster" "catalog" {
  cluster_identifier          = "catalog"
  engine                      = "docdb"
  master_username             = "catalog_admin"
  manage_master_user_password = true
  storage_encrypted           = false #@@
}
''', D_S3, "public_bucket")

T = "unencrypted_disk"
add(T, "EBS volume, explicit false", "aws_ebs_volume.data", '''
resource "aws_ebs_volume" "data" {
  availability_zone = "eu-west-1b"
  size              = 200
  type              = "gp3"
  encrypted         = false #@@
}
''', D_IAM, "wildcard_iam")
add(T, "EBS volume, attribute missing", "aws_ebs_volume.scratch", '''
resource "aws_ebs_volume" "scratch" { #@@
  availability_zone = "eu-west-1a"
  size              = 80
  type              = "gp3"
}
''', D_SSH, "open_ssh")
add(T, "Instance root volume, explicit false", "aws_instance.build", '''
resource "aws_instance" "build" {
  ami           = "ami-0abcdef1234567890"
  instance_type = "t3.large"

  metadata_options {
    http_tokens = "required"
  }

  root_block_device {
    volume_size = 60
    encrypted   = false #@@
  }
}
''', D_S3, "public_bucket")
add(T, "Launch template volume, explicit false", "aws_launch_template.workers", '''
resource "aws_launch_template" "workers" {
  name_prefix   = "workers-"
  image_id      = "ami-0abcdef1234567890"
  instance_type = "m6i.large"

  metadata_options {
    http_tokens = "required"
  }

  block_device_mappings {
    device_name = "/dev/xvda"

    ebs {
      volume_size = 100
      encrypted   = "false" #@@
    }
  }
}
''', D_DB, "unencrypted_database")
add(T, "Instance data volume via variable default", "aws_instance.cache", '''
variable "encrypt_volumes" {
  type    = bool
  default = false
}

resource "aws_instance" "cache" {
  ami           = "ami-0abcdef1234567890"
  instance_type = "r6i.large"

  metadata_options {
    http_tokens = "required"
  }

  root_block_device {
    encrypted = true
  }

  ebs_block_device {
    device_name = "/dev/sdf"
    volume_size = 120
    encrypted   = var.encrypt_volumes #@@
  }
}
''', D_IAM, "wildcard_iam")

T = "public_database"
add(T, "RDS instance publicly accessible", "aws_db_instance.portal", '''
resource "aws_db_instance" "portal" {
  identifier                  = "portal"
  engine                      = "postgres"
  instance_class              = "db.t3.medium"
  allocated_storage           = 50
  username                    = "portal_admin"
  manage_master_user_password = true
  storage_encrypted           = true
  publicly_accessible         = true #@@
}
''', D_SSH, "open_ssh")
add(T, "Aurora instance publicly accessible", "aws_rds_cluster_instance.events", '''
resource "aws_rds_cluster" "events" {
  cluster_identifier          = "events"
  engine                      = "aurora-mysql"
  master_username             = "events_admin"
  manage_master_user_password = true
  storage_encrypted           = true
}

resource "aws_rds_cluster_instance" "events" {
  identifier          = "events-1"
  cluster_identifier  = aws_rds_cluster.events.id
  engine              = aws_rds_cluster.events.engine
  instance_class      = "db.r6g.large"
  publicly_accessible = true #@@
}
''', D_S3, "public_bucket")
add(T, "Cloud SQL open to 0.0.0.0/0", "google_sql_database_instance.main", '''
resource "google_sql_database_instance" "main" {
  name             = "main"
  database_version = "POSTGRES_15"
  region           = "europe-west1"

  settings {
    tier = "db-custom-2-7680"

    ip_configuration {
      ipv4_enabled = true
      ssl_mode     = "ENCRYPTED_ONLY"

      authorized_networks {
        name  = "clients"
        value = "0.0.0.0/0" #@@
      }
    }
  }
}
''', D_GCS, "public_bucket")
add(T, "Azure SQL firewall rule for all addresses", "azurerm_mssql_firewall_rule.clients", '''
variable "sql_admin_password" {
  type      = string
  sensitive = true
}

resource "azurerm_mssql_server" "crm" {
  name                          = "acme-crm-sql"
  resource_group_name           = "rg-crm"
  location                      = "westeurope"
  version                       = "12.0"
  administrator_login           = "crmadmin"
  administrator_login_password  = var.sql_admin_password
  minimum_tls_version           = "1.2"
  public_network_access_enabled = true
}

resource "azurerm_mssql_firewall_rule" "clients" {
  name             = "clients"
  server_id        = azurerm_mssql_server.crm.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "255.255.255.255" #@@
}
''', D_AZNSG, "open_ssh")
add(T, "Redshift cluster publicly accessible", "aws_redshift_cluster.bi", '''
resource "aws_redshift_cluster" "bi" {
  cluster_identifier     = "bi"
  database_name          = "bi"
  master_username        = "bi_admin"
  manage_master_password = true
  node_type              = "ra3.xlplus"
  cluster_type           = "single-node"
  encrypted              = true
  publicly_accessible    = true #@@
}
''', D_DISK, "unencrypted_disk")


def main():
    assert len(M) == 30
    order = list(range(30))
    random.Random(SEED).shuffle(order)
    if OUT.exists():
        shutil.rmtree(OUT)
    rows = []
    for n, i in enumerate(order, 1):
        t, variant, resource, code, decoy, decoy_type = M[i]
        blocks = [code.strip("\n"), decoy.strip("\n")]
        if random.Random(SEED + n).random() < 0.5:   # defect is not always first
            blocks.reverse()
        lines = "\n\n".join(blocks).split("\n")
        hits = [k for k, l in enumerate(lines, 1) if "#@@" in l]
        assert len(hits) == 1, (resource, hits)
        text = "\n".join(l.replace(" #@@", "") for l in lines) + "\n"
        mid = f"seeded_{n:02d}"
        d = OUT / mid
        d.mkdir(parents=True)
        (d / "main.tf").write_text(text, encoding="utf-8", newline="\n")
        rows.append(dict(module_id=mid, file=f"{mid}/main.tf", defect_type=t, resource=resource,
                         line=hits[0], provider=resource.replace("data.", "").split("_")[0],
                         variant=variant, decoy_type=decoy_type))
    # labels live OUTSIDE the scanned folder so no tool or LLM can read them
    with open(ROOT / "data" / "seeded_labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    print(len(rows), "modules written")


if __name__ == "__main__":
    main()
