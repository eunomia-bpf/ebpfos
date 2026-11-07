"""File outputs made as make targets in a persistent build tree.

Equal bytes keep the file and its time, so later steps see no change; a
replaced output changes in one rename or moves aside. The only file these
remove is a command's own scratch copy (docs/design/engineering.md, "Three
minutes from edit to boot"; operator 2026-11-07: "工具链里面也没任何 rm").
"""
import filecmp
import os
import tempfile
import threading
from pathlib import Path


def replace_if_changed(new, old):
    """Keep the old file and its time when the bytes are equal."""
    if old.is_file() and not old.is_symlink() and filecmp.cmp(new, old, shallow=False):
        new.unlink()
        return False
    os.replace(new, old)
    return True


def point(link, target):
    """Make link a symbolic link to target in one rename; an equal link stays."""
    link, target = Path(link), str(target)
    if link.is_symlink() and os.readlink(link) == target:
        return
    pending = link.with_name(f'.{link.name}.{os.getpid()}.{threading.get_ident()}')
    pending.symlink_to(target)
    os.replace(pending, link)


def set_aside(path):
    """Move an output that no longer holds to <name>.previous; nothing is deleted."""
    path = Path(path)
    if path.exists() or path.is_symlink():
        os.replace(path, path.with_name(path.name+'.previous'))


def share(source, target):
    """Make target the same file as source (a hard link) in one rename.

    For an output whose bytes equal its input's: the tree keeps one copy, and
    the output carries the input's time."""
    source, target = Path(source), Path(target)
    if target.exists() and os.path.samefile(source, target):
        return
    pending = target.with_name(f'.{target.name}.{os.getpid()}.{threading.get_ident()}')
    os.link(source, pending)
    os.replace(pending, target)


def write_if_changed(path, text):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as stream:
        stream.write(text)
    replace_if_changed(Path(stream.name), path)


def publish(source, target):
    """Retain an output without copying it or truncating another reader's inode."""
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temporary = Path(stream.name)
    temporary.unlink()
    temporary.hardlink_to(source)
    replace_if_changed(temporary, target)
