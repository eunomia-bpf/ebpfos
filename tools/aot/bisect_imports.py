"""Describe unresolved imports in a JIT-exported bisection selection.

This is a diagnostic after an actual whole-image relocation failure, not an
export/admission policy. Its optional subset isolates an observed failure
so other functions can be diagnosed; it does not decide an image's tiers.
"""
import argparse
import json
from pathlib import Path

from tools.aot.elf import ELF


def diagnose(entries, native):
    image = ELF(native)
    native_names = {image.symbol_name(symbol) for symbol in image.symbols if symbol[3]}
    available = set(native_names)
    for path in {entry['data'] for entry in entries if entry.get('data')}:
        pool = ELF(path)
        available.update(pool.symbol_name(symbol) for symbol in pool.symbols if symbol[3])
    imports = {}
    for entry in entries:
        obj = ELF(entry['object'])
        imports[entry['function']] = {obj.symbol_name(symbol) for symbol in obj.symbols
                                      if symbol[3] == 0 and symbol[1] >> 4 != 2
                                      and obj.symbol_name(symbol)}
        # The ordinary AOT link materializes these constants from final BTF.
        available.update(name for name in imports[entry['function']]
                         if name.startswith('__ebpfos_btf_id_'))
    selected = {entry['function'] for entry in entries}
    defects = []
    while True:
        missing = {name: sorted(imports[name]-available-selected) for name in sorted(selected)}
        missing = {name: symbols for name, symbols in missing.items() if symbols}
        if not missing:
            break
        defects.extend(dict(function=name, missing=symbols, native_body=name in native_names)
                       for name, symbols in missing.items())
        selected.difference_update(missing)
    return [entry for entry in entries if entry['function'] in selected], defects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--defects', type=Path, required=True)
    parser.add_argument('--selection', type=Path)
    args = parser.parse_args()
    selection, defects = diagnose(json.loads(args.manifest.read_text()), args.native)
    args.defects.write_text(json.dumps(defects, indent=2)+'\n')
    if args.selection:
        args.selection.write_text(json.dumps(selection, indent=2)+'\n')
    print(json.dumps(dict(open_import_defects=len(defects), remaining=len(selection))))


if __name__ == '__main__':
    main()
