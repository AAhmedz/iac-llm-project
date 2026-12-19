resource "aws_ebs_volume" "scratch" {
  availability_zone = "eu-west-1a"
  size              = 80
  type              = "gp3"
  encrypted         = true  # Ensure all data is securely encrypted
}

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
