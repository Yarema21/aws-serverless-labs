variable "queue_name" {
  description = "Name of SQS Variant 12"
  type        = string
}

resource "aws_sqs_queue" "reports_queue" {
  name                       = var.queue_name
  message_retention_seconds  = 86400 # Повідомлення живе 1 добу
  visibility_timeout_seconds = 60    # Час, який ми даємо Лямбді на роботу
}

output "queue_url" {
  value = aws_sqs_queue.reports_queue.url
}

output "queue_arn" {
  value = aws_sqs_queue.reports_queue.arn
}