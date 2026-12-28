variable "aws_region" {
  type        = string
  description = "Approved deployment region."
}
variable "vpc_id" {
  type        = string
  description = "Existing private application VPC."
}
variable "private_db_subnet_ids" {
  type        = list(string)
  description = "Private DB subnets across at least two availability zones."
  validation {
    condition     = length(var.private_db_subnet_ids) >= 2
    error_message = "At least two private DB subnets are required."
  }
}
variable "application_security_group_id" {
  type        = string
  description = "Existing application tier security group, the only permitted DB ingress."
}
variable "kms_key_arn" {
  type        = string
  description = "Customer-managed KMS key ARN for RDS encryption and managed credential."
}
variable "db_identifier" {
  type        = string
  description = "Unique application database identifier."
}
variable "final_snapshot_identifier" {
  type        = string
  description = "Unique identifier for a retained final snapshot."
}
variable "instance_class" {
  type        = string
  description = "Reviewed DB capacity; right-size from pilot usage."
  default     = "db.t4g.micro"
}
