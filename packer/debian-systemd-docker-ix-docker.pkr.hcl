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
    ansible = {
      version = "~> 1"
      source  = "github.com/hashicorp/ansible"
    }
  }
}

source "docker" "debian" {
  image          = "${var.repo}:debian-systemd"
  commit         = true
  author         = "qa@intrexx.com"
  login          = local.repo_login
  login_server   = "quay.io"
  login_username = var.repo_username
  login_password = var.repo_password
  privileged     = true
  run_command = [
    "--rm",
    "--detach",
    "--interactive",
    "--name",
    "packer-build-debian-systemd-docker-ix-docker",
    "--tty",
    "{{.Image}}"
  ]
}

build {
  sources = [
    "source.docker.debian"
  ]

  provisioner "ansible" {
    playbook_file = "./ansible/install-os-packages.yml"
    user          = "root"
    extra_arguments = [
      "--extra-vars", "ansible_connection=docker",
      "--extra-vars", "ansible_host=packer-build-debian-systemd-docker-ix-docker"
    ]
  }
  
  provisioner "ansible" {
    playbook_file = "./ansible/install-docker.yml"
    user          = "root"
    extra_arguments = [
      "--extra-vars", "ansible_connection=docker",
      "--extra-vars", "ansible_host=packer-build-debian-systemd-docker-ix-docker"
    ]
  }

  provisioner "ansible" {
    playbook_file = "./ansible/prepare-ix-docker.yml"
    user          = "root"
    extra_arguments = [
      "--extra-vars", "ansible_connection=docker",
      "--extra-vars", "ansible_host=packer-build-debian-systemd-docker-ix-docker",
      "--extra-vars", "quayio_username=${var.repo_username} quayio_password=${var.repo_password}"
    ]
  }

  post-processors {
    post-processor "docker-tag" {
      repository = var.repo
      tags       = ["debian-systemd-docker-ix-docker"]
    }
    post-processor "docker-push" {
      login          = local.repo_login
      login_server   = "quay.io"
      login_username = var.repo_username
      login_password = var.repo_password
    }
  }

}
