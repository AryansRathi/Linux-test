import helpers.ix_logs as ix_logs
import json
import pytest
import testinfra


targets = [
    "ix-main-postgresql",
    "ix-beta-postgresql",
    "ix-beta-mssql",
    "ix-beta-mariadb",
    "ix-dev-postgresql",
    "ix-dev-mssql",
]


def with_intrexx_user(command):
    return f"runuser --login intrexx --whitelist-environment=LANG --command='{command}'"


@pytest.mark.parametrize("host", targets, indirect=True)
def test_findbadcharsinportaldb(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/findbadcharsinportaldb.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"findbadcharsinportaldb.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert (
        "Portal database seems to be ok." in cmd.stdout
    ), "Bad characters found in portal database."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_diagnose(host):
    output_dest = "/tmp/ix-diagnose.zip"
    cmd = host.run(
        with_intrexx_user(f"/opt/intrexx/bin/linux/diagnose.sh -a -O:{output_dest}")
    )
    assert cmd.succeeded, f"diagnose.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert host.file(output_dest).exists, f"{output_dest} does not exist."
    if host.file("/home/intrexx/support").exists:
        host.run("rm -r /home/intrexx/support")
    host.run(with_intrexx_user(f"unzip {output_dest}"))
    expected_files = [
        "cfg/authmodule.properties",
        "cfg/daemonparams.cfg",
        "cfg/dbfilter.cfg",
        "cfg/downloadmanager.yml",
        "cfg/initial.cfg",
        "cfg/jarwhitelist.properties",
        "cfg/log4j2_console.xml",
        "cfg/log4j2_downloadupdates.xml",
        "cfg/log4j2_solr.xml",
        "cfg/LucyAuth.cfg",
        "cfg/portal_license.conf",
        "cfg/portals.yaml",
        "cfg/solr.cfg",
        "cfg/solr_license.conf",
        "cfg/solr_security.json.in",
        "cfg/solr.wcf",
        "cfg/startparams.properties",
        "cfg/stores.cfg",
        "cfg/support-diagnose.yaml",
        "cfg/systemcare_criticalcharacterrepair.cfg",
        "cfg/tablehints.cfg",
        "cfg/wrapper.conf.in",
        "log/solr.log",
        "log/solr_startup.log",
        "test/log/datagrid.log",
        "test/log/patch.log",
        "test/log/portal.log",
        "test/log/portal_startup.info",
        "test/log/portal_startup.log",
        "test/log/publishallapplications.log",
        "test/log/publishalllayouts.log",
        "test/log/publishallprocesses.log",
        "test/log/sapapi.log",
        "test/log/sendmail.log",
        "test/log/share-version.info",
        "test/log/workflow.log",
        "test/external/htmlroot/WEB-INF/web.xml",
        "test/internal/search/application_file_filter.yml",
        "test/internal/search/moduleConfig.xml",
        "test/internal/search/runtimeConfig.xml",
        "test/internal/search/solr/adapterConfig.xml",
        "test/scheduler/cfg.zip",
        "test/scheduler/logs.zip",
        "test/tomcat/localhost/xmlbase/ROOT.xml",
        "test/tomcat/conf/server.xml",
    ]
    for file in expected_files:
        assert host.file(
            f"/home/intrexx/support/{file}"
        ).exists, f"/home/intrexx/support/{file} does not exist."

    buildportal_logs = [f for f in host.check_output("ls /home/intrexx/support/log/").split() if f.startswith("buildportal")]
    assert len(buildportal_logs) > 0, "No buildportal.log found in diagnose zip."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_exportportal(host):
    export_dest = "/opt/intrexx/export/test.zip"
    if host.file(export_dest).exists:
        host.run(f"rm {export_dest}")
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/exportportal.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"exportportal.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert host.file(export_dest).exists, f"{export_dest} does not exist."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_exportportaldatabase(host):
    export_dir = "/opt/intrexx/export/db-export"
    host.run(f"runuser --user intrexx -- mkdir -p {export_dir}")
    cmd = host.run(
        with_intrexx_user(
            f"/opt/intrexx/bin/linux/exportportaldatabase.sh /opt/intrexx/org/test/ {export_dir}"
        )
    )
    assert (
        cmd.succeeded
    ), f"exportportaldatabase.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    for file in ["database.schema", "dsattribute.data", "dsuser.data"]:
        assert host.file(
            f"{export_dir}/{file}"
        ).exists, f"{export_dir}/{file} does not exist."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_listportals(host):
    cmd = host.run(with_intrexx_user("/opt/intrexx/bin/linux/listportals.sh"))
    assert cmd.succeeded, f"listportals.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    data = json.loads(cmd.stdout)
    assert any(
        portal["display_name"] == "test" for portal in data["portals"]
    ), 'Portal "test" not listed.'


@pytest.mark.parametrize("host", targets, indirect=True)
def test_listportaltemplates(host):
    cmd = host.run(with_intrexx_user("/opt/intrexx/bin/linux/listportaltemplates.sh"))
    assert (
        cmd.succeeded
    ), f"listportaltemplates.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    data = json.loads(cmd.stdout)
    assert any(
        template["name"] == "blank" for template in data["templates"]
    ), 'Portal template "blank" not listed.'


@pytest.mark.parametrize("host", targets, indirect=True)
def test_patchportal(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/patchportal.sh /opt/intrexx/org/test/"
        )
    )
    assert cmd.succeeded, f"patchportal.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert (
        "Finished portal patch. Exit code was 0." in cmd.stdout
    ), 'patchportal.sh did not output "Finished portal patch. Exit code was 0."'
    log_file_path = "/opt/intrexx/org/test/log/patch.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_patchallapplications(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/patchallapplications.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"patchallapplications.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    log_file_path = "/opt/intrexx/org/test/log/patchallapplications.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_patchalllayouts(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/patchalllayouts.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"patchalllayouts.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    log_file_path = "/opt/intrexx/org/test/log/patchalllayouts.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_patchallprocesses(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/patchallprocesses.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"patchallprocesses.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert (
        "End patching processes." in cmd.stdout
    ), 'patchallprocesses.sh did not output "End patching processes."'
    log_file_path = "/opt/intrexx/org/test/log/patchallprocesses.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_publishallapplications(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/publishallapplications.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"publishallapplications.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert (
        'Publishing application "Intrexx Share"' in cmd.stdout
    ), 'publishallapplications.sh did not output "Publishing application "Intrexx Share""'
    log_file_path = "/opt/intrexx/org/test/log/publishallprocesses.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."
    log_file_path = "/opt/intrexx/org/test/log/publishallapplications.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_publishalllayouts(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/publishalllayouts.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"publishalllayouts.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert (
        "Publishing layout default" in cmd.stdout
    ), 'publishalllayouts.sh did not output "Publishing layout default"'
    log_file_path = "/opt/intrexx/org/test/log/publishalllayouts.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_publishallprocesses(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/publishallprocesses.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"publishallprocesses.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert (
        "Publishing process" in cmd.stdout
    ), 'publishallprocesses.sh did not output "Publishing process"'
    log_file_path = "/opt/intrexx/org/test/log/publishallprocesses.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_repatch(host):
    cmd = host.run(with_intrexx_user("echo y | /opt/intrexx/bin/linux/repatch.sh"))
    assert cmd.succeeded, f"repatch.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert (
        "Finished patching." in cmd.stdout
    ), 'repatch.sh did not output "Finished patching."'
    log_file_path = "/opt/intrexx/log/repatch.log"
    assert not ix_logs.find_errors(
        [host.file(log_file_path)]
    ), f"Errors found {log_file_path}."


@pytest.mark.parametrize("host", targets, indirect=True)
def test_updatefilesfromblank(host):
    cmd = host.run(
        with_intrexx_user(
            "/opt/intrexx/bin/linux/updatefilesfromblank.sh /opt/intrexx/org/test/"
        )
    )
    assert (
        cmd.succeeded
    ), f"updatefilesfromblank.sh failed with exit code {cmd.rc}: {cmd.stderr}"


@pytest.mark.parametrize("host", ["ix-beta-postgresql-remove-portal"], indirect=True)
def test_deleteportal(host):
    # We need the portal GUID first
    portal_guid_cmd = host.run(
        """grep -oP 'sd:name="server/\K[^"]*' /opt/intrexx/org/test/internal/cfg/portal.cfg"""
    )
    assert (
        portal_guid_cmd.succeeded
    ), f"deleteportal.sh failed with exit code {portal_guid_cmd.rc}: {portal_guid_cmd.stderr}"
    portal_guid = portal_guid_cmd.stdout.strip()
    assert portal_guid, "Failed retrieving the portal guid"
    # Now actually run the script and pass it the portal GUID
    cmd = host.run(f"/opt/intrexx/bin/linux/deleteportal.sh --portalGUID={portal_guid}")
    assert (
        cmd.succeeded
    ), f"deleteportal.sh failed with exit code {cmd.rc}: {cmd.stderr}"
    assert not (
        "ERROR " in cmd.stdout
    ), f"ERROR in STDOUT of deleteportal.sh: {cmd.stdout}"
    assert not (
        "ERROR " in cmd.stderr
    ), f"ERROR in STDERR of deleteportal.sh: {cmd.stderr}"
