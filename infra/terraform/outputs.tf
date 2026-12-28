output "database_endpoint" {
  value       = aws_db_instance.database.endpoint
  description = "Private RDS endpoint; not a credential."
}

output "migration_secret_arn" {
  value       = aws_db_instance.database.master_user_secret[0].secret_arn
  description = "ARN only. Never give migration credentials to application runtime."
}

output "database_security_group_id" {
  value = aws_security_group.database.id
}
