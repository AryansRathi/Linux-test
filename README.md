# Intrexx Test Automation (Linux)

## Test VM

A dedicated test VM SSH keys for members of QA and DevOps has been set up for building the images. Connect to it with `ssh qa@linux-test-automation.dev.unitedplanet.de`. The VM is running on Titan > Entwicklung and has a snapshot `Testing environment ready` which can be used as a starting point with ansible, packer, pytest and everything set up and ready.

```sh
# Pull the latest changes from git
git pull

# Build new docker test images
./build-all-images.sh

# Run the tests
py.test -v -n 4
```

## Windows

On windows, you will need to install the WSL first. In Powershell: `wsl --install`.
The following commands are Linux commands and should be run inside the WSL if you are using Windows.
Install python and required python packages: `apt install python3 python3-pip docker packer ansible`

## Build

The docker images are built with packer and provisioned with ansible.
Set the `PKR_VAR_repo_password` environment variable to access the `quay.io/intrexx/intrexx-testing` private repo on quay.io (default): `export PKR_VAR_repo_password=THEPASSWORD`
Set the `PKR_VAR_ix_archive_username` environment variable to access the intrexx archive at `archive.intrexx.com`: `export PKR_VAR_ix_archive_username=THEUSERNAME`
Set the `PKR_VAR_ix_archive_password` environment variable to access the intrexx archive at `archive.intrexx.com`: `export PKR_VAR_ix_archive_password=THEPASSWORD`

In the root of this repository:

```sh
# Initialize packer to make it install the required plugins
packer init packer/install-intrexx.pkr.hcl

# Build the debian base image with systemd
packer build packer/debian-systemd.pkr.hcl

# Build the debian base image with systemd and docker
packer build packer/debian-systemd-docker.pkr.hcl

# Build an image with a provisioned database and intrexx installed
# db_engine indicates which database engine to provision and to use.
# ix_branch can be one of "main", "beta" (same as "release"), "dev",
# "old" (currently, this is ix-21.03) or a feature branch under the "feature/" path.
# For beta, intrexx will installed from https://archive.dev.unitedplanet.com/release/steady/latest/setup/intrexx-linux-latest.tar.gz.
# To select a release version other than "steady", set the variable: `-var "beta_version=11.9.3"`
packer build -var "ix_branch=[main|beta|dev|old|my_awesome_feature]" -var "db_engine=[postgresql|mssql]" packer/install-intrexx.pkr.hcl

# Update intrexx inside a docker container and commit that container to a new image
packer build -var "base=[main|beta|old|my_awesome_feature]" -var "target=[beta|dev]" -var "db_engine=[postgresql|mssql]" packer/update-intrexx.pkr.hcl
```

## Test

The tests assert that the states of the according docker images are correct. E.g. the image created after updating intrexx from main to dev is expected to have two version files.

### Dependencies

Tests are run with testinfra in pytest. It takes care of starting and stopping the docker containers, executing and evaluating the test cases against the appropriate containers. The tests can optionally run in parallel using `pytest-xdist`.

Install the required python modules: `pip install docker filelock pyyaml pytest pytest-testinfra pytest-xdist`.

### Run the tests

Pulling the docker images from the private quay.io repository needs authentication. Set the `QUAYIO_PASSWORD` environment variable and optionally also `QUAYIO_USERNAME` (default: intrexx+qa_bot): `export QUAYIO_PASSWORD=THEPASSWORD`

In the root directory of the repo:

```sh
# Pull the latest state of the framework and tests
git pull

# Run the tests
py.test -v -n 4
```

#### Concurrency and performance

You can set the amount of workers concurrently executing the test cases with `-n`. Use `-n auto` to have as many workers as you have CPU cores.

#### Linux

Make sure you have enough available file descriptors to prevent errors like `Failed to create inotify object: Too many open files`. On your host:

```sh
# /etc/sysctl.conf
fs.inotify.max_user_watches = 524288
fs.inotify.max_user_instances = 512
```

Then apply the changes with `sudo sysctl -p`.

#### Windows with WSL

Set the cache directory to a writable directory, e.g. `py.test -v -n 4 -o cache_dir=/tmp/pytest`.

Configure the resources allocated to WSL by creating `C:\Users\MyUser\.wslconfig`:

```ini
[wsl2]
memory=4GB
processors=16
swap=8GB
```

### Development

Run pytest with the `--skip-pull` flag to skip pulling docker images from the repository.
Run pytest with the `--use-running-containers` flag to skip creating new containers on start.
Run pytest with the `--skip-teardown` flag to skip stopping and removing the running containers.

## Todo

- Oracle DB (waiting for https://united-planet.atlassian.net/browse/IX-24038)
- MariaDB (waiting for https://united-planet.atlassian.net/browse/SHARE-5240)
- Unify with the MyVM setup playbooks? https://gitserver.dev.unitedplanet.de/devops/ansible-ix-automation
- Integrate the Intrexx Log Scanner

## New Tests Todo

### Test scripts

- $INTREXX_HOME/bin/linux/anonymizeportal.sh
- $INTREXX_HOME/bin/linux/migratedb.sh ?
- $INTREXX_HOME/bin/linux/portal.sh ?
- Add some HTTP requests as smoke tests. E.g. sign in, open share, global search
