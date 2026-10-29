"""Carry the census compiler's bound runtime captures into its AOT manifest."""
import argparse
import json
from pathlib import Path
import subprocess

from tools.aot.elf import ELF, RELA
from tools.aot.link import read_tiers


def bind(native, prepared, manifest, compiler, output):
    image = ELF(native)
    affected = set()
    for rel in image.sections:
        if rel.header[1] == 4 and image.sections[rel.header[7]].name.startswith(('runtime_ptr_', 'runtime_shift_')):
            for at in range(0, len(rel.data), RELA.size):
                _, info, _ = RELA.unpack_from(rel.data, at)
                affected.add(image.symbol_sections[info >> 32])
    names = {name for _, name, section, _, _ in image.functions() if section in affected}
    units = {row['function']: Path(prepared)/row['id']/'source.bc'
             for row in read_tiers(Path(prepared)/'preparation.csv')}
    entries = json.loads(Path(manifest).read_text())
    folder = Path(output).parent/'runtime-captures'
    folder.mkdir(exist_ok=True)
    for index, entry in enumerate(entries):
        name = entry['function']
        if name not in names:
            continue
        source = units.get(name)
        if source is None:
            raise ValueError('runtime capture needs its original lowered census unit: '+name)
        result = folder/f'{index}.json'
        subprocess.run([str(compiler), '--captures', str(source), name, str(result)], check=True)
        entry['runtime_captures'] = json.loads(result.read_text())
    Path(output).write_text(json.dumps(entries, indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('native', 'prepared', 'manifest', 'compiler', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    bind(args.native, args.prepared, args.manifest, args.compiler.resolve(), args.output)


if __name__ == '__main__':
    main()
