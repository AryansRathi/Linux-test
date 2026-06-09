import pytest
import testinfra


targets = [
    "ix-main-updated-to-dev-postgresql",
    "ix-main-updated-to-beta-postgresql",
    "ix-beta-updated-to-dev-mssql",
    "ix-old-updated-to-dev-postgresql",
    "ix-old-updated-to-beta-postgresql",
]


@pytest.mark.parametrize("host", targets, indirect=True)
def test_two_version_files_present(host):
    ls = host.file("/opt/intrexx").listdir()
    version_files = [file for file in ls if file.endswith(".version")]
    assert len(version_files) == 2, "There are not exactly 2 version files."
