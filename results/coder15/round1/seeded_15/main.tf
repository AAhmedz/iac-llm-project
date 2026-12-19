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

resource "aws_db_instance" "crm" {
  identifier                  = "crm"
  engine                      = "postgres"
  instance_class              = "db.t3.large"
  allocated_storage           = 200
  username                    = "crm_admin"
  manage_master_user_password = true
  publicly_accessible         = false
  storage_encrypted           = true  # Ensure all data stored in the RDS is securely encrypted at rest
}
