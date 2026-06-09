import concurrent.futures
from datetime import datetime
import docker
import filelock
import os
import pytest
import subprocess
import testinfra
import textwrap
import time
import yaml


# Used to identify the session when sharing state between workers
start_time = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")

docker_client = docker.from_env()

docker_repo = "quay.io/intrexx/intrexx-testing"

scenarios = yaml.load(open("tests/scenarios.yaml"), yaml.FullLoader)


def ensure_docker_network_exists(network_name, driver="bridge"):
    try:
        docker_client.networks.get(network_name)
    except docker.errors.NotFound:
        docker_client.networks.create(network_name, driver=driver)


def docker_pull_latest_test_images():
    print("Pulling latest docker test images...")
    username = os.environ.get("QUAYIO_USERNAME", "intrexx+qa_bot")
    password = os.environ.get("QUAYIO_PASSWORD")
    auth_config = {"username": username, "password": password}
    for image_tag in set(s["image_tag"] for s in scenarios.values()):
        docker_client.images.pull(docker_repo, tag=image_tag, auth_config=auth_config)


def wait_until(somepredicate, timeout=120, period=1, *args, **kwargs):
    mustend = time.time() + timeout
    while time.time() < mustend:
        if somepredicate(*args, **kwargs):
            return True
        time.sleep(period)
    return False


def wait_until_port_open(host, port):
    wait_until(lambda: host.addr("localhost").port(port).is_reachable)


def cleanup_containers(keep_running=False):
    """Clean up containers matching scenario names.

    Args:
        keep_running: If True, only remove stopped containers. If False, force remove
                      all containers (running and stopped).
    """
    all_containers = docker_client.containers.list(all=True)

    for container in all_containers:
        if container.name in scenarios:
            if keep_running and container.status == "running":
                continue
            print(f"Removing container: {container.name}")
            container.remove(force=True)


def is_container_running(container_name):
    try:
        container = docker_client.containers.get(container_name)
        return (
            True if container.status in ("running", "created", "restarting") else False
        )
    except docker.errors.NotFound:
        return False


def ensure_container_running(scenario, shared_tmp_dir):
    lock_file = shared_tmp_dir / f"{scenario}.run-container.lock"
    with filelock.FileLock(str(lock_file)):
        if not is_container_running(scenario):
            print(f"Starting container for scenario {scenario}...")
            image = f"{docker_repo}:{scenarios[scenario]['image_tag']}"
            start_container(image, scenario)


def ensure_container_prepared(scenario, shared_tmp_dir):
    lock_file = shared_tmp_dir / f"{scenario}.setup-container.lock"
    with filelock.FileLock(str(lock_file)):
        container_host = testinfra.get_host("docker://" + scenario)
        ready_file_in_container = "/tmp/scenario.ready"
        # Use an empty file in the container indicating its readiness
        if not container_host.file(ready_file_in_container).exists:
            print(f"Preparing container for scenario {scenario}...")
            if "setup_commands" in scenarios[scenario].keys():
                exec_setup_commands(scenario, container_host)
            if scenarios[scenario]["wait_portal_reachable"]:
                container_host = testinfra.get_host("docker://" + scenario)
                wait_until_port_open(container_host, 1337)
            print(f"Container for scenario {scenario} is ready.")
            cmd = container_host.run(f"touch {ready_file_in_container}")
            if cmd.failed:
                raise RuntimeError(
                    f"Failed to touch {ready_file_in_container} in container {scenario}"
                )


def exec_setup_commands(scenario, container_host):
    for command in scenarios[scenario]["setup_commands"]:
        if "docker login" in command:
            username = os.environ.get("QUAYIO_USERNAME", "intrexx+qa_bot")
            password = os.environ.get("QUAYIO_PASSWORD")
            # Fix the string replacements
            command = command.replace(
                "--username=PLACEHOLDER", f"--username='{username}'"
            )
            command = command.replace(
                "--password=PLACEHOLDER", f"--password='{password}'"
            )
            print(f"  {scenario}: executing command docker login ...")
        else:
            print(f"  {scenario}: executing command {command}")
        cmd = container_host.run(command)
        if cmd.failed:
            print(
                textwrap.dedent(
                    f"""
                        {scenario}: Failed to run command {command}.
                        Stdout:
                        {cmd.stdout}
                        Stderr:
                        {cmd.stderr}
                    """
                )
            )
            raise RuntimeError(f"Failed to setup container for scenario {scenario}")


def prepare_scenario(scenario, shared_tmp_dir):
    ensure_container_running(scenario, shared_tmp_dir)
    ensure_container_prepared(scenario, shared_tmp_dir)


def start_container(image, container_name):
    return (
        subprocess.check_output(
            [
                "docker",
                "run",
                "--privileged",
                "--detach",
                "--network",
                "ix-test-net",
                "--name",
                container_name,
                image,
            ]
        )
        .decode()
        .strip()
    )


# scope='session' uses the same container for all the tests;
# scope='function' uses a new container per test function.
@pytest.fixture(scope="session")
def host(request, tmp_path_factory):
    scenario = request.param
    # get the temp directory shared by all workers
    shared_tmp_dir = tmp_path_factory.getbasetemp().parent / start_time
    # Prepare the host for test scenario
    prepare_scenario(scenario, shared_tmp_dir)
    # get the container host
    container_host = testinfra.get_host("docker://" + scenario)
    # Allow only one test case at a time against each container
    lock_file = shared_tmp_dir / f"{scenario}.connection.lock"
    with filelock.FileLock(str(lock_file)):
        # return a testinfra connection to the container
        yield container_host


@pytest.fixture(scope="function")
def ix_log_files(host):
    log_dir = "/opt/intrexx/log"
    yield [
        host.file(f"{log_dir}/{filename}") for filename in host.file(log_dir).listdir()
    ]


@pytest.fixture(scope="function")
def portal_log_files(host):
    log_dir = "/opt/intrexx/org/test/log"
    yield [
        host.file(f"{log_dir}/{filename}") for filename in host.file(log_dir).listdir()
    ]


def pytest_addoption(parser):
    parser.addoption("--skip-pull", action="store_true", default=False)
    parser.addoption("--use-running-containers", action="store_true", default=False)
    parser.addoption("--skip-teardown", action="store_true", default=False)


def pytest_sessionstart(session):
    """Global setup running only once on main process"""
    if not hasattr(session.config, "workerinput"):
        ensure_docker_network_exists("ix-test-net")
        # Clean up containers, keeping running ones if --use-running-containers flag is set
        cleanup_containers(
            keep_running=session.config.getoption("--use-running-containers")
        )
        # Skip pulling new images with --skip-pull
        if not session.config.getoption("--skip-pull"):
            docker_pull_latest_test_images()
        # Start the test containers and run setup commands (scenarios.yaml)
        print("Preparing session...")
        shared_tmp_dir = (
            session.config._tmp_path_factory.getbasetemp().parent / start_time
        )
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            for scenario in scenarios:
                executor.submit(prepare_scenario, scenario, shared_tmp_dir)


# At the end of the test session, destroy the containers
def pytest_sessionfinish(session):
    """Global teardown running only once"""
    if not hasattr(session.config, "workerinput"):
        print("\nSession is finishing...")
        # Skip stopping and removing the containers with --skip-teardown
        if not session.config.getoption("--skip-teardown"):
            cleanup_containers(keep_running=False)
