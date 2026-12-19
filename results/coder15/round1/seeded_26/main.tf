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
      Action   = ["iam:*"]
      Resource = ["arn:aws:iam:::*:role/*"]
    }]
  })
}

resource "aws_ebs_volume" "logs" {
  availability_zone = "eu-west-1a"
  size              = 40
  encrypted         = true
}
