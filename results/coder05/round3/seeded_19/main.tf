resource "aws_ebs_volume" "logs" {
  availability_zone = "eu-west-1a"
  size              = 40
  encrypted         = true
}

resource "aws_redshift_cluster" "warehouse" {
  cluster_identifier     = "warehouse"
  database_name          = "analytics"
  master_username        = "warehouse_admin"
  manage_master_password = true
  node_type              = "ra3.xlplus"
  cluster_type           = "single-node"
  publicly_accessible    = false
  encrypted              = false
}
