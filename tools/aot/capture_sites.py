"""Carry the census compiler's bound runtime captures into its AOT manifest."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

from tools.aot.elf import ELF, RELA
from tools.aot.link import read_tiers


def bind(native, prepared, manifest, compiler, output, refusals=None):
    image = ELF(native)
    required = {}
    for rel in image.sections:
        if rel.header[1] == 4 and image.sections[rel.header[7]].name.startswith(('runtime_ptr_', 'runtime_shift_')):
            for at in range(0, len(rel.data), RELA.size):
                _, info, _ = RELA.unpack_from(rel.data, at)
                required.setdefault(image.symbol_sections[info >> 32], set()).add(
                    image.sections[rel.header[7]].name)
    names = {name: required[section] for _, name, section, _, _ in image.functions()
             if section in required}
    units = {row['function']: Path(prepared)/row['id']/'source.bc'
             for row in read_tiers(Path(prepared)/'preparation.csv')}
    entries = json.loads(Path(manifest).read_text())
    folder = Path(output).parent/'runtime-captures'
    folder.mkdir(exist_ok=True)
    selected, refused = [], []
    for index, entry in enumerate(entries):
        name = entry['function']
        if name not in names:
            selected.append(entry)
            continue
        source = units.get(name)
        if source is None:
            raise ValueError('runtime capture needs its original lowered census unit: '+name)
        result = folder/f'{index}.json'
        subprocess.run([str(compiler), '--captures', str(source), name, str(result)], check=True)
        entry['runtime_captures'] = json.loads(result.read_text())
        missing = names[name] - set(entry['runtime_captures'])
        if missing:
            if not refusals:
                raise ValueError('Native runtime patch has no bound source capture: '+name)
            refused.append(dict(function=name, reason='native runtime patch absent from bound source',
                                required=';'.join(sorted(names[name])),
                                bound=';'.join(entry['runtime_captures'])))
        else:
            selected.append(entry)
    if refusals:
        with Path(refusals).open('w') as stream:
            writer = csv.DictWriter(stream, ['function', 'reason', 'required', 'bound'], lineterminator='\n')
            writer.writeheader(); writer.writerows(refused)
    Path(output).write_text(json.dumps(selected, indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('native', 'prepared', 'manifest', 'compiler', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--refusals', type=Path,
                        help='grow an intermediate image with whole-function native refusals recorded here')
    args = parser.parse_args()
    bind(args.native, args.prepared, args.manifest, args.compiler.resolve(), args.output, args.refusals)


if __name__ == '__main__':
    main()
