"""The base environment variables every upstream server may receive.

The SDK merges its own defaults into whatever it is given, so this list can't remove one.
A contract test starts a real child process and fails if it sees a variable not listed here.
Don't add a name just to make that test pass: check what the variable exposes first.
"""

import sys

WINDOWS_VARIABLES = frozenset(
    {
        "APPDATA",
        "COMSPEC",
        "HOMEDRIVE",
        "HOMEPATH",
        "LOCALAPPDATA",
        "PATH",
        "PATHEXT",
        "PROCESSOR_ARCHITECTURE",
        "PROGRAMDATA",
        "PROGRAMFILES",
        "PROGRAMFILES(X86)",
        "PROGRAMW6432",
        "SYSTEMDRIVE",
        "SYSTEMROOT",
        "TEMP",
        "USERNAME",
        "USERPROFILE",
        "WINDIR",
    }
)
POSIX_VARIABLES = frozenset({"HOME", "LOGNAME", "PATH", "SHELL", "TERM", "USER"})

BASE_VARIABLES = WINDOWS_VARIABLES if sys.platform == "win32" else POSIX_VARIABLES
