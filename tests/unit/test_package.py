import importlib
import pkgutil

import mcp_bastion


def test_every_module_imports() -> None:
    names = [
        module.name
        for module in pkgutil.walk_packages(mcp_bastion.__path__, "mcp_bastion.")
        # Alembic executes these inside its own migration context.
        if ".migrations" not in module.name
    ]

    for name in names:
        importlib.import_module(name)

    assert "mcp_bastion.domain.ports" in names
