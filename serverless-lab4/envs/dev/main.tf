provider "aws" {
  region = "eu-central-1"
}

locals {
  prefix = "mykhaylyuk-yarema-12"
}

# 1. Сховище S3 для звітів
module "s3_reports" {
  source      = "../../modules/s3"
  bucket_name = "${local.prefix}-reports-storage"
}

# 2. Черга SQS для запитів
module "sqs_queue" {
  source     = "../../modules/sqs"
  queue_name = "${local.prefix}-reports-queue"
}

# 3. Обчислення (Lambda) - з'єднуємо з S3 та SQS
module "backend" {
  source        = "../../modules/lambda"
  function_name = "${local.prefix}-api-handler"
  source_file   = "${path.root}/../../src/app.py"

  # Передача даних між модулями
  sqs_arn = module.sqs_queue.queue_arn
  sqs_url = module.sqs_queue.queue_url
  s3_arn  = module.s3_reports.bucket_arn
  s3_name = module.s3_reports.bucket_name
}

# 4. Вхідний шлюз (API Gateway)
module "api" {
  source               = "../../modules/api_gateway"
  api_name             = "${local.prefix}-http-api"
  lambda_invoke_arn    = module.backend.invoke_arn
  lambda_function_name = module.backend.function_name
  lambda_role_name     = module.backend.role_name 
}

# Вивід посилання на API 
output "api_url" {
  value = module.api.api_endpoint
}