"""WK's regenerable node-disk storage; compressed evidence stays durable."""
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path('/var/tmp/ebpfos-wk')
CAP_BYTES = 40_000_000_000
RESERVE_BYTES = 4_000_000_000


def allocated(root=None):
    root = Path(root or ROOT)
    root.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(['du', '-sB1', root], capture_output=True, text=True)
    # Active workers delete intermediate files while du traverses them. GNU
    # du still prints its total on ENOENT; that race must not kill the reader
    # of a compiler worker's stdout pipe. Other measurement errors stay fatal.
    if result.returncode and not (result.returncode == 1 and result.stdout.strip()
            and result.stderr.strip() and all(line.endswith('No such file or directory')
                for line in result.stderr.splitlines())):
        result.check_returncode()
    return int(result.stdout.split()[0])


def place(path, root=ROOT):
    """Preserve logical tool paths while moving only regenerable work."""
    path = Path(path).absolute()
    if path.is_symlink() and path.exists():
        return path
    root.mkdir(parents=True, exist_ok=True)
    if allocated(root) >= CAP_BYTES - RESERVE_BYTES:
        raise RuntimeError('WK scratch reserve reached; retain checkpoints before retrying')
    backing = root / ('work-' + path.name)
    if path.is_symlink():
        path.unlink()
    if path.exists():
        if backing.exists():
            raise RuntimeError('scratch backing already exists: ' + str(backing))
        shutil.move(str(path), str(backing))
    else:
        backing.mkdir()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(backing, target_is_directory=True)
    return path


def configured_build(path):
    root = os.environ.get('EBPFOS_WK_SCRATCH_ROOT')
    if root:
        return place(path, Path(root))
    Path(path).mkdir(parents=True)
    return path
