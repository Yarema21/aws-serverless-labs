variable "api_name" { type = string }
variable "lambda_invoke_arn" { type = string }
variable "lambda_function_name" { type = string }
variable "lambda_role_name" { type = string } 

resource "aws_apigatewayv2_api" "http_api" {
  name          = var.api_name
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.http_api.id
  name        = "$default"
  auto_deploy = true
}

# Твій основний вузол інтеграції
resource "aws_apigatewayv2_integration" "lambda_integration" {
  api_id                 = aws_apigatewayv2_api.http_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = var.lambda_invoke_arn
  payload_format_version = "2.0"
}

# Маршрут для Лаб. 4 (Proxy)
resource "aws_apigatewayv2_route" "any_route" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "ANY /{proxy+}"
  target    = "integrations/${aws_apigatewayv2_integration.lambda_integration.id}"
}

# НОВИЙ МАРШРУТ ДЛЯ ЛАБ. 5 (Textract)
# ТУТ БУЛА ПОМИЛКА: тепер посилаємося на lambda_integration
resource "aws_apigatewayv2_route" "ai_route" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "POST /reports/scan"
  target    = "integrations/${aws_apigatewayv2_integration.lambda_integration.id}"
}

# Політика для виклику Лямбди
resource "aws_iam_role_policy" "api_gw_invoke" {
  name = "api_gw_invoke_policy"
  role = var.lambda_role_name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action   = "lambda:InvokeFunction"
      Effect   = "Allow"
      Resource = "*"
    }]
  })
}

resource "aws_lambda_permission" "api_gw" {
  statement_id  = "AllowExecutionFromAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = var.lambda_function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}

output "api_endpoint" { value = aws_apigatewayv2_api.http_api.api_endpoint }