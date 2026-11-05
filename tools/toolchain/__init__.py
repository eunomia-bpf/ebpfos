"""Locate the tools built by the project's CMake/Ninja toolchain."""
from contextlib import contextmanager
import fcntl
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HOME = Path('/workspaces/.agent-state/toolchain')
PROJECT = ROOT / 'tools/componentizer/whole_kernel/llvm_bpf'


@contextmanager
def configured():
    # Different source snapshots retain their own Ninja dependencies.
    work = HOME / hashlib.sha256(str(ROOT).encode()).hexdigest()[:16]
    work.mkdir(parents=True, exist_ok=True)
    with (work / 'build.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        subprocess.run(['cmake', '-S', str(PROJECT), '-B', str(work), '-G', 'Ninja',
                        '-DCMAKE_CXX_COMPILER=clang++-18', '-DCMAKE_C_COMPILER=clang-18'],
                       check=True, stdout=sys.stderr)
        yield work


def path(name):
    """Build with Ninja, then retain the result for callers already using it."""
    with configured() as work:
        subprocess.run(['cmake', '--build', str(work), '--target', name],
                       check=True, stdout=sys.stderr)
        output = work / 'bin' / name
        with output.open('rb') as stream:
            key = hashlib.file_digest(stream, 'sha256').hexdigest()
        target = Path('/workspaces/store/toolchain') / key / name
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
                temporary = Path(stream.name)
            try:
                shutil.copy2(output, temporary)
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
        return target


def main(arguments=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', nargs='?')
    args = parser.parse_args(arguments)
    if args.name:
        print(path(args.name))
    else:
        with configured() as work:
            subprocess.run(['cmake', '--build', str(work)], check=True)
    return 0
