"""Recompile a source failure class and prepare the complete image transaction.

Selection uses prior component diagnostics or an undefined ELF symbol class.
Unchanged objects remain inputs; every affected holder is rebuilt.
The source and native image inputs must be unchanged; only the compiler rule
is updated. The ordinary entry link checks the resulting publication.
"""
import argparse
from fnmatch import fnmatchcase
import json
import subprocess
from pathlib import Path

from .components import Components
from .image_native import extraction_failures
from .image_source import compile_components, prepare_components


def unresolved_components(entries, symbol, *, nm='llvm-nm-18'):
    """Select all holders with an undefined ELF symbol matching the observed class."""
    holders = {}
    for entry in entries:
        holders.setdefault(str(Path(entry['object']).resolve()), set()).add(entry['component_id'])
    paths = sorted(holders)
    changed = set()
    for start in range(0, len(paths), 128):
        batch = paths[start:start+128]
        result = subprocess.run([nm, '--undefined-only', '--format=posix', *batch],
                                capture_output=True, text=True, check=True)
        current = batch[0] if len(batch) == 1 else None
        for line in result.stdout.splitlines():
            if line.endswith(':') and line[:-1] in holders:
                current = line[:-1]
            elif line.split() and fnmatchcase(line.split()[0], symbol):
                if current is None:
                    raise ValueError('undefined symbol has no object header')
                changed.update(holders[current])
    return changed


def rebuild(previous, recipe, out, failure_text=None, *, undefined_symbol=None):
    previous, out = Path(previous), Path(out)
    catalog = Components.open(previous/'catalog.json')
    old_native = json.loads((previous/'native.json').read_text())
    diagnostics = extraction_failures((previous/'extract.log').read_text())
    old_entries = json.loads((previous/'entries.json').read_text())
    if undefined_symbol is not None:
        changed = unresolved_components(old_entries, undefined_symbol)
    else:
        if failure_text is None:
            raise ValueError('a compiler failure class is required')
        changed = {r['component'] for r in old_native
                   if r['reason'] == 'source extraction refused component'
                   and failure_text in diagnostics.get(r['component'], '')}
    selected = Components({**catalog.catalog,
                          'components': [c for c in catalog.list() if c['id'] in changed]})
    recipe = dict(recipe)
    source = recipe.pop('source_ir')
    recipe.pop('catalog')
    if changed:
        entries, native = compile_components(selected, source, out/'changed', **recipe)
    else:
        entries, native = [], []
    entries = [e for e in old_entries
               if e['component_id'] not in changed] + entries
    native = [r for r in old_native if r['component'] not in changed] + native
    out.mkdir(parents=True, exist_ok=True)
    extraction = (previous/'extract.log').read_text()
    if changed:
        extraction += '\n'+(out/'changed/extract.log').read_text()
    (out/'extract.log').write_text(extraction)
    return prepare_components(catalog, entries, native, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--failure-text')
    selection.add_argument('--undefined-symbol', help='undefined ELF symbol or shell-style pattern')
    args = parser.parse_args()
    rebuild(args.previous, json.loads(args.config.read_text()), args.out, args.failure_text,
            undefined_symbol=args.undefined_symbol)


if __name__ == '__main__':
    main()
