from importlib.metadata import version

from typer.testing import CliRunner

from mcp_bastion.interfaces.cli.main import app


def test_version_command_prints_package_version() -> None:
    result = CliRunner().invoke(app, ["version"])

    assert result.exit_code == 0, result.output
    assert result.output.strip() == version("mcp-bastion")
