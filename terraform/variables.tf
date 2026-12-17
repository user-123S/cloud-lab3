variable "aws_region" {
  description = "Регіон AWS"
  type        = string
  default     = "eu-central-1"
}

variable "project" {
  description = "Префікс імен усіх ресурсів"
  type        = string
  default     = "iot-sensors"
}

variable "db_instance_class" {
  description = "Клас інстансу RDS (Free Tier: db.t3.micro або db.t4g.micro)"
  type        = string
  default     = "db.t4g.micro"
}

variable "processor_max_concurrency" {
  description = "Скільки копій обробника черги можуть працювати одночасно (мінімум 2)"
  type        = number
  default     = 2
}
