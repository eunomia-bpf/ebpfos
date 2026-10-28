"""Command dispatch only; compiler options and build recipes live in each area."""
import argparse
import importlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def command(area, operation, *arguments, source_root=None):
    """Invoke the command shipped with the selected compiler source."""
    root = Path(source_root) if source_root is not None else HERE.parents[1]
    return [sys.executable, str(root/'tools/compiler.py'), area, operation, *map(str, arguments)]


def commands():
    return {path.parent.name.replace('_', '-'): json.loads(path.read_text())
            for path in sorted(HERE.glob('*/commands.json'))}


def main(argv=None):
    available = commands()
    parser = argparse.ArgumentParser(description=__doc__)
    areas = parser.add_subparsers(dest='area', required=True)
    for area, entries in available.items():
        group = areas.add_parser(area, help=f'{area} compiler tools')
        operations = group.add_subparsers(dest='operation', required=True)
        for name, entry in entries.items():
            # The implementation owns argument parsing, including --help.
            leaf = operations.add_parser(name, add_help=False,
                                         help=entry.get('help', name))
            leaf.add_argument('arguments', nargs=argparse.REMAINDER)
    # Parse the two command words ourselves: REMAINDER otherwise consumes an
    # option only after the first positional argument, breaking --help/--out.
    arguments = list(sys.argv[1:] if argv is None else argv)
    selected = parser.parse_args(arguments[:2])
    entry = available[selected.area][selected.operation]
    arguments = arguments[2:]
    source = (HERE / selected.area.replace('-', '_') / entry['source']).resolve()
    if entry['kind'] == 'shell':
        return subprocess.call([entry['shell'], '-c',
                                '. "$0"; compiler_command "$@"',
                                str(source), *arguments])
    if entry['kind'] == 'binary':
        binary = argparse.ArgumentParser(prog=f'{parser.prog} {selected.area} {selected.operation}')
        binary.add_argument('--executable', required=True, type=Path,
                            help='built compiler tool to run')
        binary.add_argument('arguments', nargs=argparse.REMAINDER)
        options = binary.parse_args(arguments)
        forwarded = options.arguments
        if forwarded[:1] == ['--']:
            forwarded = forwarded[1:]
        return subprocess.call([str(options.executable), *forwarded])
    # Legacy imports within an area still find their siblings. Modules retain
    # their paths, so __file__, relative inputs and retained snapshots agree.
    sys.path.insert(0, str(source.parent))
    module = importlib.import_module('componentizer.' + selected.area.replace('-', '_') + '.' + source.stem)
    return module.main(arguments)
