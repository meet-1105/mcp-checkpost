import importlib
import pkgutil

import mcp_checkpost


def test_every_module_imports() -> None:
    names = [
        module.name for module in pkgutil.walk_packages(mcp_checkpost.__path__, "mcp_checkpost.")
    ]

    for name in names:
        importlib.import_module(name)

    assert "mcp_checkpost.domain.ports" in names
