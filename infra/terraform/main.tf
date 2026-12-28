# Private encrypted database foundation only; no public service is created.
resource "aws_security_group" "database" {
  name_prefix = "homevisit-db-"
  description = "HomeVisit Relay database: application tier ingress only"
  vpc_id      = var.vpc_id
  tags        = { Application = "homevisit-relay", ManagedBy = "terraform" }
}

resource "aws_vpc_security_group_ingress_rule" "app_to_database" {
  security_group_id            = aws_security_group.database.id
  referenced_security_group_id = var.application_security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
  description                  = "PostgreSQL from authorized application security group"
}

resource "aws_db_subnet_group" "private" {
  name       = var.db_identifier
  subnet_ids = var.private_db_subnet_ids
}

resource "aws_db_parameter_group" "secure" {
  name_prefix = "homevisit-pg16-"
  family      = "postgres16"
  parameter {
    name  = "rds.force_ssl"
    value = "1"
  }
}

resource "aws_db_instance" "database" {
  identifier                    = var.db_identifier
  engine                        = "postgres"
  engine_version                = "16"
  instance_class                = var.instance_class
  allocated_storage             = 20
  max_allocated_storage         = 100
  storage_type                  = "gp3"
  storage_encrypted             = true
  kms_key_id                    = var.kms_key_arn
  db_name                       = "homevisit"
  username                      = "relay_migration"
  manage_master_user_password   = true
  master_user_secret_kms_key_id = var.kms_key_arn
  db_subnet_group_name          = aws_db_subnet_group.private.name
  vpc_security_group_ids        = [aws_security_group.database.id]
  parameter_group_name          = aws_db_parameter_group.secure.name
  publicly_accessible           = false
  backup_retention_period       = 7
  deletion_protection           = true
  copy_tags_to_snapshot         = true
  skip_final_snapshot           = false
  final_snapshot_identifier     = var.final_snapshot_identifier
  auto_minor_version_upgrade    = true
  tags                           = { Application = "homevisit-relay", ManagedBy = "terraform" }
}
