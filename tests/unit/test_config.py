import hashlib
import json
from pathlib import Path

import pytest

from mcp_checkpost.infrastructure.config import ConfigError, load_config

REPO_ROOT = Path(__file__).resolve().parents[2]
SECRET = "ghp_canary_secret"  # noqa: S105
VALID = """\
version: 1
servers:
  github:
    command: npx
    args: ["-y", "example-server"]
    env: [GITHUB_TOKEN]
"""


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "checkpost.yaml"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def test_a_valid_config_loads_with_its_path_and_hash(tmp_path: Path) -> None:
    path = write(tmp_path, VALID)

    loaded = load_config(path)

    github = loaded.config.servers["github"]
    assert github.command == "npx"
    assert github.args == ["-y", "example-server"]
    assert github.env == ["GITHUB_TOKEN"]
    assert loaded.path == path
    assert loaded.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()


def test_args_and_env_are_optional(tmp_path: Path) -> None:
    loaded = load_config(write(tmp_path, "version: 1\nservers: {a: {command: x}}\n"))

    assert loaded.config.servers["a"].args == []
    assert loaded.config.servers["a"].env == []


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("", id="empty file"),
        pytest.param("# only a comment\n", id="only a comment"),
        pytest.param("- a\n- b\n", id="not a mapping"),
        pytest.param("servers: {a: {command: x}}\n", id="no version"),
        pytest.param("version: 2\nservers: {a: {command: x}}\n", id="unknown version"),
        pytest.param("version: true\nservers: {a: {command: x}}\n", id="version is a boolean"),
        pytest.param("version: 1\n", id="no servers key"),
        pytest.param("version: 1\nservers: {}\n", id="no servers"),
        pytest.param(VALID + "policy: {}\n", id="unknown top-level key"),
        pytest.param(VALID + "    tenant: acme\n", id="unknown server key"),
        pytest.param("version: 1\nservers: {a: {args: [x]}}\n", id="no command"),
        pytest.param('version: 1\nservers: {a: {command: ""}}\n', id="empty command"),
        pytest.param("version: 1\nservers: {a: {command: 5}}\n", id="command is a number"),
        pytest.param("version: 1\nservers: {a: {command: x, args: [1]}}\n", id="arg is a number"),
        pytest.param("version: 1\nservers: {a__b: {command: x}}\n", id="separator in name"),
        pytest.param("version: 1\nservers: {A: {command: x}}\n", id="uppercase name"),
        pytest.param("version: 1\nservers: {no: {command: x}}\n", id="name YAML reads as false"),
        pytest.param("version: 1\nservers: {? [a] : {command: x}}\n", id="key is a list"),
        pytest.param("version: 1\nservers: {a: {command: x\n", id="broken YAML"),
        pytest.param("version: 1\nservers: {a: {command: 2001-99-99}}\n", id="impossible date"),
        pytest.param("version: 1\n---\nversion: 1\n", id="two documents"),
        pytest.param("version: 1\nservers: !!python/name:os.system {}\n", id="python tag"),
        pytest.param("version: 1\nservers: {a: {command: !!bool x}}\n", id="bad boolean tag"),
        pytest.param("version: 1\nservers: {a: {command: !!int ''}}\n", id="bad integer tag"),
        pytest.param("version: 1\nservers: {a: {command: !!timestamp x}}\n", id="bad date tag"),
        pytest.param("version: 1\nservers: {a: {command: !!set [x]}}\n", id="bad set tag"),
        pytest.param(
            "version: 1\nservers: {a: &a {command: x}, b: {<<: *a, command: y}}\n", id="merge key"
        ),
    ],
)
def test_an_invalid_config_is_refused(tmp_path: Path, text: str) -> None:
    with pytest.raises(ConfigError):
        load_config(write(tmp_path, text))


@pytest.mark.parametrize(
    ("text", "line"),
    [
        pytest.param("version: 1\nversion: 1\n", 2, id="top level"),
        pytest.param(
            "version: 1\nservers:\n  a: {command: x}\n  a: {command: y}\n", 4, id="server name"
        ),
        pytest.param(
            "version: 1\nservers:\n  a:\n    command: x\n    command: y\n", 5, id="inside a server"
        ),
        pytest.param(
            "version: 1\npolicy:\n  a:\n    tools:\n      delete_repo: deny\n"
            "      delete_repo: allow\n",
            6,
            id="nested rule",
        ),
        pytest.param(
            "version: 1\npolicy:\n  - match:\n      - tool: x\n        tool: y\n",
            5,
            id="nested rule in a list",
        ),
        pytest.param('version: 1\n"version": 1\n', 2, id="same key, one quoted"),
    ],
)
def test_a_duplicate_key_is_refused_at_every_level(tmp_path: Path, text: str, line: int) -> None:
    with pytest.raises(ConfigError, match=f"duplicate key at line {line},"):
        load_config(write(tmp_path, text))


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(VALID + f"    token: {SECRET}\n", id="unknown key"),
        pytest.param(f"version: {SECRET}\nservers: {{a: {{command: x}}}}\n", id="wrong type"),
        pytest.param(
            f"version: 1\nservers: {{a: {{command: x, env: ['T={SECRET}']}}}}\n", id="env value"
        ),
        pytest.param(f"version: 1\ntoken: {SECRET}: x\n", id="broken YAML"),
        pytest.param(f"version: *{SECRET}\n", id="undefined alias"),
        pytest.param(
            f"version: 1\nservers: {{a: {{command: !!bool {SECRET}}}}}\n", id="bad boolean tag"
        ),
    ],
)
def test_a_refusal_never_repeats_a_value(tmp_path: Path, text: str) -> None:
    with pytest.raises(ConfigError) as excinfo:
        load_config(write(tmp_path, text))

    assert SECRET not in str(excinfo.value).lower()
    # A traceback must not print the parser's error, which quotes the input.
    assert excinfo.value.__suppress_context__


def test_loading_a_config_never_runs_code(tmp_path: Path) -> None:
    created = tmp_path / "created-by-the-config"
    call = f"!!python/object/apply:os.mkdir [{json.dumps(str(created))}]"

    with pytest.raises(ConfigError):
        load_config(write(tmp_path, f"version: 1\nservers: {{a: {{command: {call}}}}}\n"))

    assert not created.exists()


@pytest.mark.parametrize(
    ("escape", "shown"),
    [(r"\n", r"\n"), (r"\r", r"\r"), (r"\e", r"\x1b"), (r"\u202e", r"\u202e")],
    ids=["line break", "carriage return", "terminal escape", "text direction"],
)
def test_control_characters_in_a_key_are_escaped(tmp_path: Path, escape: str, shown: str) -> None:
    with pytest.raises(ConfigError) as excinfo:
        load_config(write(tmp_path, f'{VALID}"x{escape}y": 1\n'))

    assert f"x{shown}y" in str(excinfo.value)
    assert str(excinfo.value).isprintable()


def test_a_relative_path_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write(tmp_path, VALID)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ConfigError, match="absolute"):
        load_config(Path("checkpost.yaml"))


def test_a_missing_or_unreadable_file_is_refused(tmp_path: Path) -> None:
    for path in (tmp_path / "missing.yaml", tmp_path):
        with pytest.raises(ConfigError, match="cannot read"):
            load_config(path)


def test_a_file_that_is_not_utf8_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "checkpost.yaml"
    path.write_bytes(b"version: 1\nservers: {a: {command: \xff}}\n")

    with pytest.raises(ConfigError):
        load_config(path)


def test_the_example_config_loads_and_the_readme_names_its_variables() -> None:
    loaded = load_config(REPO_ROOT / "checkpost.example.yaml")

    names = {name for server in loaded.config.servers.values() for name in server.env}
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert names
    assert all(f"`{name}`" in readme for name in names)
