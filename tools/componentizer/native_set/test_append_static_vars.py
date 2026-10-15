#!/usr/bin/env python3
"""Check retained native allocations and conservative refusals on host fixtures."""
import argparse
import gzip
import importlib.util
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--projector', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, args):
        args = list(map(str, args))
        r = subprocess.run(args, capture_output=True)
        commands.append(dict(label=label, argv=args, rc=r.returncode))
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(r.stdout + r.stderr))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    source = a.out / 'fixture.c'
    source.write_text('''struct object { unsigned long value; };
static unsigned long scalar;
static struct object record;
static struct object records[1];
static struct object *pointer;
static char array[8];
static unsigned char flag;
static const unsigned long qualified = 23;
unsigned long use(void) {
 return scalar + record.value + records[0].value + (unsigned long)pointer + array[0] + flag + *(volatile const unsigned long *)&qualified;
}
int main(void) { return 0; }
''')
    elf = a.out / 'fixture'
    run('fixture', ['clang-18', '-O0', '-g', '-no-pie', source, '-o', elf])
    generator = a.out / 'generator'
    root = Path(__file__).resolve().parents[3]
    run('generator', ['clang++-18', '-std=c++17', '-I' + str(root / 'kernel/tools/lib'),
        '-I' + str(root / 'kernel/tools/include'), Path(__file__).with_suffix('.cpp'),
        '-l:libbpf.so.1', '-lelf', '-lz', '-o', generator])
    cases = ['poc', 'existing', 'overlap', 'wrong-offset', 'wrong-extent',
        'wrong-section', 'init-storage', 'missing-symbol', 'different-graph',
        'ambiguous-record', 'ambiguous-pointer', 'ambiguous-array', 'type-contract', 'variable-contract', 'external']
    cases += ['rebase-' + name for name in ('scalar','record','pointer','array','flag','qualified')]
    summary = []
    spec = importlib.util.spec_from_file_location('relink', Path(__file__).with_name('relink_registered_image.py'))
    relink = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(relink)
    for mode in cases:
        old, fresh, image, target = [a.out / (mode + suffix) for suffix in ('.old', '.fresh', '.elf', '.btf')]
        run(mode + '-inputs', [generator, elf, mode, old, fresh])
        run(mode + '-image', ['llvm-objcopy-18', '--add-section', '.BTF=' + str(old), elf, image])
        result = run(mode, [a.projector, image, fresh, target])
        names = [line.split(b'\t')[0].decode() for line in result.splitlines()]
        expected = (sorted(['scalar', 'record', 'pointer', 'array', 'flag', 'qualified'])
            if mode == 'poc' else [mode[7:]] if mode.startswith('rebase-') else [])
        assert sorted(names) == expected, (mode, names)
        if mode.startswith('rebase-'):
            run(mode + '-coordinates', [generator, elf, 'check-live', target, fresh])
        # Idempotence uses the exact same real ELF and the newly composed BTF.
        if mode == 'poc':
            wrapper, wrapped = a.out / 'wrapper.py', a.out / 'wrapped.btf'
            wrapper.write_text(relink.storage_encoder_wrapper(a.projector.resolve(),
                btf_source=image.resolve(), storage_btf=fresh.resolve()))
            assert run('wrapper', ['python3', '-P', wrapper, '--btf_encode_detached=' + str(wrapped)]) == result
            assert wrapped.read_bytes() == target.read_bytes()
            again = a.out / 'repeated.elf'
            repeated = a.out / 'repeated.btf'
            run('repeated-image', ['llvm-objcopy-18', '--update-section', '.BTF=' + str(target), image, again])
            assert not run('repeated', [a.projector, again, fresh, repeated])
            assert repeated.read_bytes() == target.read_bytes()
        summary.append(dict(case=mode, added=len(names), executed_original=False))
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
