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

variable "base" {
  type        = string
  default     = "main"
  description = "Intrexx base version in order to use the correct docker base image. [main|beta|old|my-awesome-feature]"
}

variable "db_engine" {
  type        = string
  default     = "postgresql"
  description = "Database engine in order to use the correct docker base image. [postgresql|mariadb|oracle|mssql]"
}

variable "target" {
  type        = string
  default     = "dev"
  description = "The target version to which intrexx is to be updated. [beta|dev]"
}

packer {
  required_plugins {
    docker = {
      source  = "github.com/hashicorp/docker"
      version = "~> 1"
    }
    ansible = {
      version = "~> 1"
      source  = "github.com/hashicorp/ansible"
    }
  }
}

source "docker" "the_container" {
  image          = "${var.repo}:ix-${lower(var.base)}-${var.db_engine}"
  commit         = true
  author         = "qa@intrexx.com"
  login          = local.repo_login
  login_server   = "quay.io"
  login_username = var.repo_username
  login_password = var.repo_password
  privileged     = true
  changes = [
    "EXPOSE 80",
    "EXPOSE 443",
    "EXPOSE 1337",
    "EXPOSE 5432",
    "EXPOSE 8101"
  ]
  run_command = [
    "--rm",
    "--detach",
    "--interactive",
    "--name",
    "packer-build-ix-${lower(var.base)}-updated-to-${var.target}-${var.db_engine}",
    "--tty",
    "{{.Image}}"
  ]
}

build {
  sources = [
    "source.docker.the_container"
  ]

  provisioner "ansible" {
    playbook_file = "./ansible/update-intrexx.yml"
    user          = "root"
    extra_arguments = [
      "--extra-vars", "ansible_connection=docker",
      "--extra-vars", "ansible_host=packer-build-ix-${lower(var.base)}-updated-to-${var.target}-${var.db_engine}",
      "--extra-vars", "target_ix_version=${var.target} db_engine=${var.db_engine}"
    ]
  }

  post-processors {
    post-processor "docker-tag" {
      repository = var.repo
      tags       = ["ix-${lower(var.base)}-updated-to-${var.target}-${var.db_engine}"]
    }
    post-processor "docker-push" {
      login          = local.repo_login
      login_server   = "quay.io"
      login_username = var.repo_username
      login_password = var.repo_password
    }
  }
}