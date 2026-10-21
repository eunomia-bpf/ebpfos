"""Place regenerable compilation work beside an explicitly relocated cache."""
from pathlib import Path


def unit_directory(build, cache_root=None):
    work = Path(build) / 'source-units'
    if work.is_symlink() and not work.exists():
        work.unlink()  # Lost scratch is regenerated from the retained inputs.
    if not work.exists() and cache_root is not None:
        blobs = Path(cache_root) / 'blobs'
        if blobs.is_symlink() and blobs.resolve().is_dir():
            backing = blobs.resolve().parent / 'unit-work' / Path(build).name
            backing.mkdir(parents=True, exist_ok=True)
            work.symlink_to(backing, target_is_directory=True)
    work.mkdir(exist_ok=True)
    return work
