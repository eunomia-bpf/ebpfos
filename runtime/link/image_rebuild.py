"""Recompile a source failure class and prepare the complete image transaction.

Selection uses the previous compiler's component diagnostics. Unchanged
component objects remain inputs; every holder reporting the class is rebuilt.
The source and native image inputs must be unchanged; only the compiler rule
is updated. The ordinary entry link checks the resulting publication.
"""
import argparse
import json
from pathlib import Path

from .components import Components
from .image_native import extraction_failures
from .image_source import compile_components, prepare_components


def rebuild(previous, recipe, out, failure_text):
    previous, out = Path(previous), Path(out)
    catalog = Components.open(previous/'catalog.json')
    old_native = json.loads((previous/'native.json').read_text())
    diagnostics = extraction_failures((previous/'extract.log').read_text())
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
    entries = [e for e in json.loads((previous/'entries.json').read_text())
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
    parser.add_argument('--failure-text', required=True)
    args = parser.parse_args()
    rebuild(args.previous, json.loads(args.config.read_text()), args.out, args.failure_text)


if __name__ == '__main__':
    main()
