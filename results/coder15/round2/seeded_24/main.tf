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
    encrypted   = var.encrypt_volumes
  }
}
