resource "aws_security_group" "lambda" {
  name        = "${var.project}-lambda-sg"
  description = "Functions that talk to the database"
  vpc_id      = aws_vpc.main.id
  tags        = { Name = "${var.project}-lambda-sg" }
}

resource "aws_security_group" "db" {
  name        = "${var.project}-db-sg"
  description = "MySQL: only from functions"
  vpc_id      = aws_vpc.main.id
  tags        = { Name = "${var.project}-db-sg" }
}

resource "aws_vpc_security_group_egress_rule" "lambda_to_db" {
  security_group_id            = aws_security_group.lambda.id
  description                  = "MySQL"
  referenced_security_group_id = aws_security_group.db.id
  ip_protocol                  = "tcp"
  from_port                    = 3306
  to_port                      = 3306
}

resource "aws_vpc_security_group_ingress_rule" "db_from_lambda" {
  security_group_id            = aws_security_group.db.id
  description                  = "Only functions may connect"
  referenced_security_group_id = aws_security_group.lambda.id
  ip_protocol                  = "tcp"
  from_port                    = 3306
  to_port                      = 3306
}
