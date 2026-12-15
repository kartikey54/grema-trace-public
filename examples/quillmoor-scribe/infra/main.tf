terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.70" }
  }
  backend "s3" {
    bucket = "quillmoor-tfstate"
    key    = "prod/terraform.tfstate"
    region = "ca-central-1"
  }
}

provider "aws" {
  region = var.region
}

module "eks" {
  source          = "terraform-aws-modules/eks/aws"
  cluster_name    = "scribe-prod"
  cluster_version = "1.31"
}

resource "aws_kms_key" "data" {
  description         = "Scribe data at rest"
  enable_key_rotation = true
}

resource "aws_s3_bucket" "audio" {
  bucket = "quillmoor-scribe-audio"
}

resource "aws_s3_bucket_lifecycle_configuration" "audio" {
  bucket = aws_s3_bucket.audio.id
  rule {
    id     = "expire-audio"
    status = "Enabled"
    expiration { days = 30 }
  }
}

resource "aws_db_instance" "notes" {
  identifier        = "scribe-notes"
  engine            = "postgres"
  instance_class    = "db.r6g.large"
  storage_encrypted = true
  kms_key_id        = aws_kms_key.data.arn
}
