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

variable "ix_archive_username" {
  type      = string
  default   = ""
  sensitive = true
}

variable "ix_archive_password" {
  type      = string
  default   = ""
  sensitive = true
}

locals {
  repo_login = length(var.repo_password) != 0
}

variable "beta_version" {
  type        = string
  default     = "steady"
  description = "Replace steady in https://archive.dev.unitedplanet.com/release/steady/latest/setup/intrexx-linux-latest.tar.gz"
}

variable "db_engine" {
  type        = string
  default     = "postgresql"
  description = "The database engine to provision. [postgresql|mariadb|oracle|mssql]"
}

variable "ix_branch" {
  type        = string
  default     = "main"
  description = "The branch to use for the Intrexx installation. [main|beta|dev|old|my-awesome-feature]"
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
  image          = "${var.repo}:debian-systemd-docker"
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
    "packer-build-ix-${lower(var.ix_branch)}-${var.db_engine}",
    "--tty",
    "{{.Image}}"
  ]
}

build {
  sources = [
    "source.docker.the_container"
  ]

  provisioner "ansible" {
    playbook_file = "./ansible/provision-database.yml"
    user          = "root"
    extra_arguments = [
      "--extra-vars", "ansible_connection=docker",
      "--extra-vars", "ansible_host=packer-build-ix-${lower(var.ix_branch)}-${var.db_engine}",
      "--extra-vars", "db_engine=${var.db_engine}"
    ]
  }

  provisioner "ansible" {
    playbook_file = "./ansible/install-intrexx.yml"
    user          = "root"
    extra_arguments = [
      "--extra-vars", "ansible_connection=docker",
      "--extra-vars", "ansible_host=packer-build-ix-${lower(var.ix_branch)}-${var.db_engine}",
      "--extra-vars", "ix_branch=${var.ix_branch}",
      "--extra-vars", "db_engine=${var.db_engine}",
      "--extra-vars", "beta_version=${var.beta_version}",
      "--extra-vars", "ix_archive_username=${var.ix_archive_username}",
      "--extra-vars", "ix_archive_password=${var.ix_archive_password}"
    ]
  }

  post-processors {
    post-processor "docker-tag" {
      repository = var.repo
      tags       = ["ix-${lower(var.ix_branch)}-${var.db_engine}"]
    }
    post-processor "docker-push" {
      login          = local.repo_login
      login_server   = "quay.io"
      login_username = var.repo_username
      login_password = var.repo_password
    }
  }
}