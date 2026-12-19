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

data "aws_iam_policy_document" "ops" {
  statement {
    effect    = "Allow"
    actions   = ["*"]
    resources = ["arn:aws:iam:::*:role/*"]
  }
}

resource "aws_iam_policy" "ops" {
  name   = "ops-team"
  policy = data.aws_iam_policy_document.ops.json
}
