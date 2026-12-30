import hashlib
from importlib.metadata import version
from pathlib import Path

from typer.testing import CliRunner

from mcp_checkpost.interfaces.cli.main import app


def test_version_command_prints_package_version() -> None:
    result = CliRunner().invoke(app, ["version"])

    assert result.exit_code == 0, result.output
    assert result.output.strip() == version("mcp-checkpost")


def test_check_config_logs_the_path_and_hash_to_stderr(tmp_path: Path) -> None:
    path = tmp_path / "checkpost.yaml"
    path.write_text("version: 1\nservers: {a: {command: x}}\n", encoding="utf-8")

    result = CliRunner().invoke(app, ["check-config", "--config", str(path)])

    assert result.exit_code == 0, result.output
    assert result.stdout == ""
    assert str(path) in result.stderr
    assert hashlib.sha256(path.read_bytes()).hexdigest() in result.stderr


def test_check_config_refuses_a_bad_config(tmp_path: Path) -> None:
    path = tmp_path / "checkpost.yaml"
    path.write_text("version: 1\nservers: {a: {command: x}}\nextra: 1\n", encoding="utf-8")

    result = CliRunner().invoke(app, ["check-config", "--config", str(path)])

    assert result.exit_code == 2
    assert result.stdout == ""
    assert "refused" in result.stderr
    assert "extra" in result.stderr


def test_a_key_cannot_forge_a_second_log_line(tmp_path: Path) -> None:
    path = tmp_path / "checkpost.yaml"
    path.write_text(
        'version: 1\nservers: {a: {command: x}}\n"x\\nconfig accepted: fake": 1\n', encoding="utf-8"
    )

    result = CliRunner().invoke(app, ["check-config", "--config", str(path)])

    assert result.exit_code == 2
    assert len(result.stderr.splitlines()) == 1


def test_check_config_requires_the_config_option() -> None:
    result = CliRunner().invoke(app, ["check-config"])

    assert result.exit_code == 2
    assert result.stdout == ""
    assert "Missing option" in result.stderr
