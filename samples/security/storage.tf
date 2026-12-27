# TRAINING ONLY - do not deploy.
resource "aws_s3_bucket" "lab" {
  bucket = "coachdevops-lab04-demo-example"
}

resource "aws_s3_bucket_public_access_block" "lab" {
  bucket                  = aws_s3_bucket.lab.id
  block_public_acls       = false
  block_public_policy     = false
  ignore_public_acls      = false
  restrict_public_buckets = false
}
