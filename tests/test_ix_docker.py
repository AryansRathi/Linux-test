import pytest
import testinfra


targets = [
    "ix-in-docker-rootful-blank",
    "ix-in-docker-rootless-blank",
    "ix-in-docker-rootless-test-portal",
    "ix-in-docker-rootful-test-portal",
]


@pytest.mark.parametrize("host", targets, indirect=True)
def test_port_1337_open(host):
    assert host.addr("localhost").port(1337).is_reachable, "Port 1337 is not open."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_intrexx_running(host):
    cmd = host.run("docker inspect -f {{.State.Status}} intrexx-in-docker-intrexx-1")

    assert cmd.stdout.strip() == "running", "Intrexx-1 is not running"


@pytest.mark.parametrize("host", targets, indirect=True)
def test_intrexx_init_exited(host):
    cmd = host.run(
        "docker inspect -f {{.State.Status}} intrexx-in-docker-intrexx-init-1"
    )

    assert cmd.stdout.strip() == "exited", "Intrexx-init-1 is not running"


@pytest.mark.parametrize("host", targets, indirect=True)
def test_solr_init_exited(host):
    cmd = host.run("docker inspect -f {{.State.Status}} intrexx-in-docker-solr-init-1")

    assert cmd.stdout.strip() == "exited", "Intrexx-solr-init-1 is not running"


@pytest.mark.parametrize("host", targets, indirect=True)
def test_zookeeper_running(host):
    cmd = host.run("docker inspect -f {{.State.Status}} intrexx-in-docker-zookeeper-1")

    assert (
        cmd.stdout.strip() == "running"
    ), "Intrexx-in-docker-zookeeper-1 is not running"


@pytest.mark.parametrize("host", targets, indirect=True)
def test_db_running(host):
    cmd = host.run("docker inspect -f {{.State.Status}}  intrexx-in-docker-db-1")

    assert cmd.stdout.strip() == "running", "intrexx-in-docker-db is not running"


@pytest.mark.parametrize("host", targets, indirect=True)
def test_port_8101_open(host):
    assert host.addr("localhost").port(8101).is_reachable, "Port 8101 is closed."
