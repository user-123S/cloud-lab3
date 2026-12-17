output "ingest_url" {
  description = "Адреса приймача: TARGET_URL для емулятора"
  value       = "${aws_apigatewayv2_stage.default.invoke_url}measurements"
}

output "api_url" {
  value = aws_apigatewayv2_stage.default.invoke_url
}

output "api_key" {
  description = "Ключ для заголовка x-api-key: terraform output -raw api_key"
  value       = random_password.api_key.result
  sensitive   = true
}

output "queue_url" {
  value = aws_sqs_queue.measurements.url
}

output "db_endpoint" {
  description = "Адреса бази (доступна лише зсередини VPC)"
  value       = aws_db_instance.main.address
}
