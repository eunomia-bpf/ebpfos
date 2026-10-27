"""Run census and evaluation subcommands with python3 -m tools.eval."""
from pathlib import Path
import sys

# Absolute entry paths let retained source trees run from any working directory.
if __package__:
    from .cli import main
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.eval.cli import main

if __name__ == '__main__':
    raise SystemExit(main())
