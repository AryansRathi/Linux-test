variable "repo" {
  type        = string
  default     = "quay.io/intrexx/intrexx-testing"
  description = "The docker repository where to push the resulting images"
}

variable "repo_username" {
  type    = string
  default = "intrexx+qa_bot"
}

variable "repo_password" {
  type      = string
  default   = ""
  sensitive = true
}

locals {
  repo_login = length(var.repo_password) != 0
}

packer {
  required_plugins {
    docker = {
      source  = "github.com/hashicorp/docker"
      version = "~> 1"
    }
  }
}

source "docker" "debian" {
  image          = "debian:bookworm-slim"
  commit         = true
  author         = "qa@intrexx.com"
  login          = local.repo_login
  login_server   = "quay.io"
  login_username = var.repo_username
  login_password = var.repo_password
  changes = [
    "WORKDIR /root",
    "ENV DEBIAN_FRONTEND=noninteractive",
    "ENV LANG=de_DE.UTF-8",
    "ENV LC_CTYPE=de_DE.UTF-8",
    "ENV LC_NUMERIC=de_DE.UTF-8",
    "ENV LC_TIME=de_DE.UTF-8",
    "ENV LC_COLLATE=de_DE.UTF-8",
    "ENV LC_MONETARY=de_DE.UTF-8",
    "ENV LC_MESSAGES=de_DE.UTF-8",
    "ENV LC_PAPER=de_DE.UTF-8",
    "ENV LC_NAME=de_DE.UTF-8",
    "ENV LC_ADDRESS=de_DE.UTF-8",
    "ENV LC_TELEPHONE=de_DE.UTF-8",
    "ENV LC_MEASUREMENT=de_DE.UTF-8",
    "ENV LC_IDENTIFICATION=de_DE.UTF-8",
    "ENV SUPATH=$PATH",
    "ENV PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
    "CMD [\"/lib/systemd/systemd\"]"
  ]
}

build {
  sources = [
    "source.docker.debian"
  ]

  provisioner "shell" {
    script = "./packer/provision-debian-with-systemd.sh"
  }

  post-processors {
    post-processor "docker-tag" {
      repository = var.repo
      tags       = ["debian-systemd"]
    }
    post-processor "docker-push" {
      login          = local.repo_login
      login_server   = "quay.io"
      login_username = var.repo_username
      login_password = var.repo_password
    }
  }
}