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


def manifest(records, *, native_image=None, selection=None):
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
                if int(row['error']):
                    decisions.append(decision)
                    continue
                tier = {'0': 'verified', '1': 'trusted'}.get(row['tier'], row['tier'])
                obj = path.parent/row['file']
                functions = list(ELF(obj).functions())
                for _, name, _, _, _ in functions:
                    decision = dict(program=row['program'],index=row['index'],
                                    function=name,tier=tier,selected=False,reason='export failed')
                    decisions.append(decision)
                    if name in entries and (entries[name]['tier'] == 'verified' or tier == 'trusted'):
                        decision['reason'] = 'another export supplies this body'
                        continue
                    if name in entries:
                        for old in decisions[:-1]:
                            if old['function'] == name and old['selected']:
                                old.update(selected=False, reason='verified export supplies this body')
                    entries[name] = dict(function=name, object=str(obj.resolve()), tier=tier)
                    if native is not None and name not in native:
                        entries[name]['new'] = True
                    decision.update(selected=True, reason='selected original function')
    if selection and decisions:
        write_tiers(selection, decisions)
    return list(entries.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('records', type=Path, nargs='+')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native', type=Path,
                        help='identify JIT definitions absent from the optimized native image')
    parser.add_argument('--selection', type=Path)
    args = parser.parse_args()
    entries = manifest(args.records, native_image=args.native,
                       selection=args.selection or args.output.with_suffix('.selection.csv'))
    args.output.write_text(json.dumps(entries, indent=2)+'\n')


if __name__ == '__main__':
    main()
