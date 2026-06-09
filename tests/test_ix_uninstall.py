import pytest
import testinfra


targets = [
    "ix-dev-uninstalled-postgresql",
    "ix-beta-uninstalled-mssql",
]


@pytest.mark.parametrize("host", targets, indirect=True)
def test_intrexx_dir_removed(host):
    assert not host.file("/opt/intrexx").exists, "/opt/intrexx still exists."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_port_1337_closed(host):
    assert (
        not host.addr("localhost").port(1337).is_reachable
    ), "Port 1337 is still open."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_portal_service_not_running(host):
    assert not host.service(
        "upixp_intrexx_test"
    ).is_running, "Service upixp_intrexx_test is still running."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_portal_service_removed(host):
    assert not host.service(
        "upixp_intrexx_test"
    ).exists, "Service upixp_intrexx_test still exists."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_port_8101_closed(host):
    assert (
        not host.addr("localhost").port(8101).is_reachable
    ), "Port 8101 is still open."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_solr_service_not_running(host):
    assert not host.service(
        "upixsolr_intrexx"
    ).is_running, "Service upixsolr_intrexx is still running."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_solr_service_removed(host):
    assert not host.service(
        "upixsolr_intrexx"
    ).exists, "Service upixsolr_intrexx still exists."
