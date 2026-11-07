"""Locate the retained source-unit work in the owning build tree."""
from pathlib import Path


def unit_directory(build):
    work = Path(build) / 'source-units'
    if work.is_symlink() and not work.exists():
        work.unlink()  # Lost scratch is regenerated from the retained inputs.
    work.mkdir(exist_ok=True)
    return work
