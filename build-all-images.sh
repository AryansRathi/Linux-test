#!/bin/bash


packer build packer/debian-systemd.pkr.hcl

packer build packer/debian-systemd-docker.pkr.hcl

packer build packer/debian-systemd-docker-ix-docker.pkr.hcl

packer build -var "ix_branch=main" -var "db_engine=postgresql" packer/install-intrexx.pkr.hcl



packer build -var "ix_branch=beta" -var "db_engine=postgresql" packer/install-intrexx.pkr.hcl

packer build -var "ix_branch=beta" -var "db_engine=mssql" packer/install-intrexx.pkr.hcl

packer build -var "ix_branch=beta" -var "db_engine=mariadb" packer/install-intrexx.pkr.hcl



packer build -var "ix_branch=dev" -var "db_engine=postgresql" packer/install-intrexx.pkr.hcl

packer build -var "ix_branch=dev" -var "db_engine=mssql" packer/install-intrexx.pkr.hcl



packer build -var "ix_branch=old" -var "db_engine=postgresql" packer/install-intrexx.pkr.hcl



packer build -var "base=main" -var "target=dev" -var "db_engine=postgresql" packer/update-intrexx.pkr.hcl

packer build -var "base=beta" -var "target=dev" -var "db_engine=mssql" packer/update-intrexx.pkr.hcl

packer build -var "base=main" -var "target=beta" -var "db_engine=postgresql" packer/update-intrexx.pkr.hcl

packer build -var "base=old" -var "target=beta" -var "db_engine=postgresql" packer/update-intrexx.pkr.hcl

packer build -var "base=old" -var "target=dev" -var "db_engine=postgresql" packer/update-intrexx.pkr.hcl
