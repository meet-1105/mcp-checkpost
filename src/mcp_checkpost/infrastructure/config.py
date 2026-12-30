"""Loads ``checkpost.yaml``. Anything unexpected in the file is an error.

Error messages give a location and a reason, never a value: a secret may be in the file by
mistake, and messages end up in logs. The location does include key names, so a secret used
as a key would be shown.
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

# No underscores, which leaves "__" free to separate a server's name from its tools' names.
ServerName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
VariableName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")]


class ConfigError(Exception):
    """The config file can't be used, so the gateway must not start."""


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, hide_input_in_errors=True)


class ServerConfig(_StrictModel):
    """How to start one upstream server."""

    command: Annotated[str, Field(min_length=1)]
    args: list[str] = []
    env: list[VariableName] = []
    """Names only. The values come from the gateway's own environment."""


class Config(_StrictModel):
    """The whole config file."""

    # Not Literal[1], which would accept true: in Python, True == 1.
    version: Annotated[int, Field(ge=1, le=1)]
    servers: Annotated[dict[ServerName, ServerConfig], Field(min_length=1)]


@dataclass(frozen=True)
class LoadedConfig:
    """A valid config, with the path and hash of the exact bytes it was read from."""

    path: Path
    sha256: str
    config: Config


class _KeyProblemError(yaml.MarkedYAMLError):
    """A key is repeated or isn't text."""


class _StrictLoader(yaml.SafeLoader):
    """Refuses repeated keys, which ``SafeLoader`` resolves silently: the last one wins."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        seen: set[str] = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            if not isinstance(key, str):
                raise _KeyProblemError(problem="key is not text", problem_mark=key_node.start_mark)
            if key in seen:
                raise _KeyProblemError(problem="duplicate key", problem_mark=key_node.start_mark)
            seen.add(key)
        return super().construct_mapping(node, deep)


def load_config(path: Path) -> LoadedConfig:
    """Read and validate the config file.

    Raises:
        ConfigError: The path is relative, or the file can't be read or isn't valid.
    """
    if not path.is_absolute():
        raise ConfigError("the config path must be absolute")
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise ConfigError(f"cannot read the file ({type(error).__name__})") from None
    try:
        config = Config.model_validate(_parse(raw))
    except ValidationError as error:
        raise ConfigError(_describe(error)) from None
    return LoadedConfig(path=path, sha256=hashlib.sha256(raw).hexdigest(), config=config)


def _parse(raw: bytes) -> object:
    try:
        # _StrictLoader is a SafeLoader, so it can't build arbitrary Python objects.
        return yaml.load(raw.decode("utf-8-sig"), Loader=_StrictLoader)  # noqa: S506
    except yaml.MarkedYAMLError as error:
        # PyYAML's own wording can quote the file, so only our messages are passed on.
        problem = error.problem if isinstance(error, _KeyProblemError) else "invalid YAML"
        mark = error.problem_mark
        where = f" at line {mark.line + 1}, column {mark.column + 1}" if mark else ""
        raise ConfigError(f"{problem}{where}") from None
    except Exception:  # A bad tag, such as "!!int ''", can make PyYAML raise almost anything.
        raise ConfigError("the file is not valid UTF-8 YAML") from None


def _describe(error: ValidationError) -> str:
    problems = error.errors(include_input=False, include_context=False, include_url=False)
    return "; ".join(
        f"{'.'.join(_printable(str(part)) for part in problem['loc']) or 'file'}: {problem['msg']}"
        for problem in problems
    )


def _printable(text: str) -> str:
    """Escape line breaks and other control characters, which could forge a log line."""
    return "".join(
        char if char.isprintable() else char.encode("unicode_escape").decode("ascii")
        for char in text
    )
