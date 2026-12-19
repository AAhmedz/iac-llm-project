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
  publicly_accessible = false
}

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
