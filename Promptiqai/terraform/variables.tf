variable "project"            { default = "promptiq" }
variable "environment"        { default = "prod" }
variable "aws_region"         { default = "ap-south-1" }
variable "node_instance_type" { default = "m5.xlarge" }
variable "db_password" {
  description = "RDS master password"
  sensitive   = true
}
