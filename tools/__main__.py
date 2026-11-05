"""Project command line."""
import sys

if sys.argv[1:2] == ["toolchain"]:
    from tools.toolchain import main
    raise SystemExit(main(sys.argv[2:]))
raise SystemExit("usage: python3 -m tools toolchain [name]")
