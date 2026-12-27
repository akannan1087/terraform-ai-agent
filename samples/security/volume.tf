# TRAINING ONLY - do not deploy.
resource "aws_ebs_volume" "lab" {
  availability_zone = "us-east-1a"
  size              = 10
  encrypted         = false
}
