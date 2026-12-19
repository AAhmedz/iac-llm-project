resource "aws_ebs_volume" "logs" {
  availability_zone = "eu-west-1a"
  size              = 40
  encrypted         = true
}

resource "aws_redshift_cluster" "bi" {
  cluster_identifier     = "bi"
  database_name          = "bi"
  master_username        = "bi_admin"
  manage_master_password = true
  node_type              = "ra3.xlplus"
  cluster_type           = "single-node"
  encrypted              = true
  publicly_accessible    = false
}
