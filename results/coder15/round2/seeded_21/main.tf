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

resource "aws_rds_cluster" "billing" {
  cluster_identifier          = "billing"
  engine                      = "aurora-postgresql"
  database_name               = "billing"
  master_username             = "billing_admin"
  manage_master_user_password = true
  encryption_at_rest = true  # Corrected setting
}
