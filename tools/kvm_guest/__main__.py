"""Launch a bounded guest: python3 -m tools.kvm_guest."""
from pathlib import Path
import sys

if __package__:
    from . import cli
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from kvm_guest import cli

if __name__ == '__main__':
    cli()
