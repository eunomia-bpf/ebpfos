"""Command output formats shared by host tools and guest controls."""
import gzip
import json
from pathlib import Path
import subprocess


def run_logged(argv, log, *, check=True, **kwargs):
    """Capture a command and retain its combined output before checking status."""
    result = subprocess.run(list(map(str, argv)), capture_output=True, **kwargs)
    Path(log).write_bytes(gzip.compress(result.stdout + result.stderr))
    if check:
        result.check_returncode()
    return result


def run_recorded(argv, commands, record, *, newline='', check=True, **kwargs):
    """Retain the existing text command ledger, including a failed command."""
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True, **kwargs)
    commands.append(dict(argv=argv, rc=result.returncode,
                         stdout=result.stdout, stderr=result.stderr))
    Path(record).write_text(json.dumps(commands, indent=2) + newline)
    if check:
        result.check_returncode()
    return result
