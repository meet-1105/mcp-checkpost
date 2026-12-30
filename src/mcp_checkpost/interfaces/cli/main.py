"""The ``mcp-checkpost`` command."""

from importlib.metadata import version as package_version
from pathlib import Path
from typing import Annotated

import typer

from mcp_checkpost.infrastructure.config import ConfigError, load_config

app = typer.Typer(name="mcp-checkpost", no_args_is_help=True)


@app.callback()
def main() -> None:
    """A local security gateway between one AI agent and its MCP servers."""


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(package_version("mcp-checkpost"))


@app.command()
def check_config(
    config: Annotated[Path, typer.Option(help="Absolute path to checkpost.yaml.")],
) -> None:
    """Check a config file. Exits with 2 if the gateway would refuse to start on it."""
    try:
        loaded = load_config(config)
    except ConfigError as error:
        typer.echo(f"config refused: {config}: {error}", err=True)
        raise typer.Exit(2) from None
    typer.echo(f"config accepted: {loaded.path} sha256={loaded.sha256}", err=True)
