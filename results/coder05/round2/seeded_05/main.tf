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

resource "aws_instance" "build" {
  ami           = "ami-0abcdef1234567890"
  instance_type = "t3.large"

  metadata_options {
    http_tokens = "required"
  }

  root_block_device {
    volume_size = 60
    encrypted   = false
  }
}
