"""Turn the build guest's A1 export records into linker input.

The tier is read from the exported program record. Failed exports remain
failures; neither a verifier rejection nor a native identity body is trusted
eBPF. Existing census guests can export after their ordinary load/fixup pass.
"""
import argparse
import csv
import json
from pathlib import Path

from tools.aot.elf import ELF
from tools.aot.link import write_tiers


def manifest(records, *, native_image=None, limit=None, selection=None):
    native = None
    if native_image:
        native = {}
        for _, name, _, _, _ in ELF(native_image, relocatable=False).functions():
            native[name] = native.get(name, 0)+1
    entries, decisions = {}, []
    for path in records:
        path = Path(path)
        with path.open() as stream:
            for row in csv.DictReader(stream):
                decision = dict(program=row['program'], index=row['index'], function='',
                                tier=row['tier'], selected=False, reason='export failed')
                decisions.append(decision)
                if int(row['error']):
                    continue
                tier = {'0': 'verified', '1': 'trusted'}.get(row['tier'])
                if tier is None:
                    raise ValueError('Exporter record has no eBPF tier: '+str(path))
                obj = path.parent/row['file']
                functions = list(ELF(obj).functions())
                if len(functions) != 1:
                    raise ValueError('Expected one original function per A1 object: '+str(obj))
                name = functions[0][1]
                decision.update(function=name, tier=tier)
                if native is not None and native.get(name, 0) != 1:
                    decision['reason'] = 'no native function' if name not in native else 'ambiguous native function'
                    continue
                if name in entries and (entries[name]['tier'] == 'verified' or tier == 'trusted'):
                    decision['reason'] = 'another export supplies this body'
                    continue
                if name not in entries and limit is not None and len(entries) >= limit:
                    decision['reason'] = 'staged image limit'
                    continue
                if name in entries:
                    for old in decisions[:-1]:
                        if old['function'] == name and old['selected']:
                            old.update(selected=False, reason='verified export supplies this body')
                entries[name] = dict(function=name, object=str(obj.resolve()), tier=tier)
                decision.update(selected=True, reason='selected original function')
    if selection and decisions:
        write_tiers(selection, decisions)
    return list(entries.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('records', type=Path, nargs='+')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native', type=Path,
                        help='omit build-program wrappers and report ambiguous private function names')
    parser.add_argument('--limit', type=int, help='initial staged image size; omit for all available original functions')
    parser.add_argument('--selection', type=Path)
    args = parser.parse_args()
    if args.limit is not None and args.limit <= 0:
        parser.error('--limit must be positive')
    entries = manifest(args.records, native_image=args.native, limit=args.limit,
                       selection=args.selection or args.output.with_suffix('.selection.csv'))
    args.output.write_text(json.dumps(entries, indent=2)+'\n')


if __name__ == '__main__':
    main()
