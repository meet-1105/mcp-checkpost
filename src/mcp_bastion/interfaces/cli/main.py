"""The ``bastion`` command."""

from importlib.metadata import version as package_version

import typer

app = typer.Typer(name="bastion", no_args_is_help=True)


@app.callback()
def main() -> None:
    """Administer an mcp-bastion gateway."""


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(package_version("mcp-bastion"))
