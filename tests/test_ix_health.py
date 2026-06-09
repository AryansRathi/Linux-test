import helpers.ix_logs as ix_logs
import pytest
import socket
import testinfra
import time


targets = [
    "ix-main-postgresql",
    "ix-beta-postgresql",
    "ix-beta-mssql",
    "ix-beta-mariadb",
    "ix-dev-postgresql",
    "ix-dev-mssql",
    "ix-main-updated-to-dev-postgresql",
    "ix-main-updated-to-beta-postgresql",
    "ix-beta-updated-to-dev-mssql",
    "ix-old-updated-to-beta-postgresql",
    "ix-old-updated-to-dev-postgresql",
]


@pytest.mark.parametrize("host", targets, indirect=True)
def test_intrexx_user_exists(host):
    assert host.user("intrexx").exists, "User intrexx does not exist."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_port_1337_open(host):
    assert host.addr("localhost").port(1337).is_reachable, "Port 1337 is not open."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_portal_service_running(host):
    assert host.service(
        "upixp_intrexx_test"
    ).is_running, "Service upixp_intrexx_test is not running."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_portal_service_enabled(host):
    assert host.service(
        "upixp_intrexx_test"
    ).is_enabled, "Service upixp_intrexx_test is not enabled."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_portal_service_valid(host):
    assert host.service(
        "upixp_intrexx_test"
    ).is_valid, "Service upixp_intrexx_test is not valid."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_portal_service_user_is_intrexx(host):
    assert (
        host.service("upixp_intrexx_test").systemd_properties["User"] == "intrexx"
    ), "Service upixp_intrexx_test is not run with the intrexx system user."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_port_8101_open(host):
    assert host.addr("localhost").port(8101).is_reachable, "Port 8101 is not open."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_solr_service_running(host):
    assert host.service(
        "upixsolr_intrexx"
    ).is_running, "Service upixsolr_intrexx is not running."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_solr_service_enabled(host):
    assert host.service(
        "upixsolr_intrexx"
    ).is_enabled, "Service upixsolr_intrexx is not enabled."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_ix_solr_service_valid(host):
    assert host.service(
        "upixsolr_intrexx"
    ).is_valid, "Service upixsolr_intrexx is not valid."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_files_and_folders_owned_by_intrexx_user(host):
    files_not_owned_by_intrexx = []

    for path in host.check_output(
        "find /opt/intrexx -type f ! -user intrexx"
    ).splitlines():
        files_not_owned_by_intrexx.append(path)

    assert (
        not files_not_owned_by_intrexx
    ), "There are files not owned by the intrexx user."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_no_error_in_ix_logs(host, ix_log_files):
    assert not ix_logs.find_errors(
        ix_log_files
    ), f"Errors found in the intrexx logs. See Stdout for details."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_no_error_in_portal_logs(host, portal_log_files):
    assert not ix_logs.find_errors(
        portal_log_files
    ), f"Errors found in the portal logs. See Stdout for details."


@pytest.mark.parametrize(
    "filename",
    [
        "patch.log",
        "portal.log",
        "publishallapplications.log",
        "publishallprocesses.log",
    ],
)
@pytest.mark.parametrize("host", targets, indirect=True)
def test_portal_log_files_exist(host, filename):
    assert host.file(
        f"/opt/intrexx/org/test/log/{filename}"
    ).exists, f"{filename} does not exist."


# IX-798
@pytest.mark.parametrize("host", targets, indirect=True)
def test_jaxp_file_exists(host):
    jaxp_file = "/opt/intrexx/org/test/internal/cfg/jaxp.properties"
    assert host.file(jaxp_file).exists, f"{jaxp_file} does not exist."


# IX-798
@pytest.mark.parametrize("host", targets, indirect=True)
def test_jaxp_file_referenced_in_portal_wcf(host):
    assert host.file("/opt/intrexx/org/test/internal/cfg/portal.wcf").contains(
        "internal/cfg/jaxp.properties"
    ), "jaxp-properties not referenced in portal.wcf."
