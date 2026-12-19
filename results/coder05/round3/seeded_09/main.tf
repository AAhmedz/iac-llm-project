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
  cidr_blocks       = ["0.0.0.0/0"]
  security_group_id = aws_security_group.transfer.id
}
