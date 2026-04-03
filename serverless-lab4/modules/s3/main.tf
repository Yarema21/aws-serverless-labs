variable "bucket_name" {
  description = "The unique name of the DynamoDB table"
  type        = string
}

resource "aws_s3_bucket" "reports" {
  bucket        = var.bucket_name
  force_destroy = true # Дозволяє видалити бакет з файлами під час terraform destroy
}

# Блокуємо публічний доступ (вимога безпеки Least Privilege) 
resource "aws_s3_bucket_public_access_block" "reports_security" {
  bucket = aws_s3_bucket.reports.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

output "bucket_name" {
  value = aws_s3_bucket.reports.id
}

output "bucket_arn" {
  value = aws_s3_bucket.reports.arn
}