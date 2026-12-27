# TRAINING ONLY - do not deploy.
resource "aws_security_group" "lab" {
  name        = "lab04-demo"
  description = "Training-only security group"

  ingress {
    description = "Insecure practice example"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
