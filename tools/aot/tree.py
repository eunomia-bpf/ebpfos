"""Small steps of the persistent rung tree (tools/aot/tree.mk) that need the module list."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from tools.aot.lower_unit import write_if_changed


def roles(tree):
    """Native entry roles from the original Native/Source planner."""
    inputs = tree/'inputs'
    modules = json.loads((inputs/'source-modules.json').read_text())
    sys.stdout.flush()
    subprocess.run([str(tree/'compiler/link-units'), modules[0], str(inputs/'native.vmlinux'),
                    *[arg for module in modules[1:] for arg in ('--source-module', module)]], check=True)


def callable_symbols(tree):
    """Native functions a unit may call: every native symbol except bodies private to their holders."""
    raw = tree/'raw'
    entries = json.loads((raw/'native-entry-roles.log').read_text())['entries']
    private = {entry['symbol'] for entry in entries if entry.get('private_to_holders')}
    names = set((raw/'native-symbols.log').read_text().splitlines()) - private
    write_if_changed(tree/'inputs/native-callable-symbols.txt', ''.join(name+'\n' for name in sorted(names)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['roles', 'callable'])
    parser.add_argument('--tree', type=Path, required=True)
    args = parser.parse_args()
    {'roles': roles, 'callable': callable_symbols}[args.step](args.tree.resolve())


if __name__ == '__main__':
    main()
