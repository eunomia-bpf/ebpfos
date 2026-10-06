#!/usr/bin/env python3
"""Trace a retained image, publish its cohort, and reload unchanged real entries."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LANE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('pin', 'work', 'out', 'build', 'objects', 'canonical-manifest',
                 'compiler-tools', 'inventory-tool', 'koperation-bindings',
                 'btf-id-tool', 'libbpf', 'cut-functions', 'cut-bindings'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--kernel-commit', required=True)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--p-table', type=Path,
                        help='existing image-independent compiler rule table to retain with the pin')
    args = parser.parse_args()
    for name, value in vars(args).items():
        if isinstance(value, Path):
            setattr(args, name, value.resolve())
    pin, work, raw = args.pin, args.work, args.out
    work.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    # R may advance its tables while the guest boots; reports must use the
    # same root identities and cut inventory that the loader consumed.
    inputs = raw / 'inputs'
    inputs.mkdir(exist_ok=True)
    for name in ('build', 'cut_functions', 'cut_bindings'):
        target = inputs / (name.replace('_', '-') + '.tsv')
        shutil.copyfile(getattr(args, name), target)
        setattr(args, name, target)
    manifest = json.loads(args.canonical_manifest.read_text())
    rule_table = args.p_table or Path(manifest.get(
        'compiler_rule_table', str(Path(manifest['image']).parent / 'p-source-table.tsv')))
    if rule_table.is_file():
        target = pin / 'p-source-table.tsv'
        if rule_table.resolve() != target.resolve():
            shutil.copyfile(rule_table, target)
    shutil.copyfile(args.canonical_manifest.parent / manifest['functions'],
                    inputs / 'canonical-executed.tsv')
    manifest['functions'] = 'canonical-executed.tsv'
    args.canonical_manifest = inputs / 'canonical.json'
    args.canonical_manifest.write_text(json.dumps(manifest, indent=2) + '\n')

    def run(argv, log):
        print('START ' + log, flush=True)
        with (raw / log).open('w') as output:
            subprocess.run(list(map(str, argv)), cwd=ROOT, stdout=output,
                           stderr=subprocess.STDOUT, check=True)
        print('DONE ' + log, flush=True)

    # Existing shell harnesses remove successful guest rootfs and initrds.
    trace = work / 'trace'
    run([LANE / 'run.sh', pin / 'image.bzImage', trace], 'trace-driver.log')
    (raw / 'trace').mkdir(exist_ok=True)
    for name in ('console.log', 'image.sha256', 'qemu-exit.txt', 'cpio.log'):
        shutil.copyfile(trace / name, raw / 'trace' / name)
    features = work / 'features'
    run([ROOT / 'tools/componentizer/sections/capture-features.sh',
         pin / 'image.bzImage', pin / 'vmlinux', features], 'features-driver.log')
    shutil.copytree(features, raw / 'features', dirs_exist_ok=True)
    shutil.copyfile(features / 'feature-bits.tsv', pin / 'feature-bits.tsv')
    run([args.compiler_tools / 'native-symbols', pin / 'System.map',
         pin / 'native-symbols.tsv'], 'native-symbols.log')
    run([args.inventory_tool, '--input', pin / 'linked-ir.bc', '--out',
         pin / 'inventory', '--count', '0', '--native-addresses',
         pin / 'native-symbols.tsv'], 'inventory.log')
    run([args.compiler_tools / 'cut-authority', '--btf-functions',
         pin / 'vmlinux', pin / 'native-btf-functions.txt'], 'btf-functions.log')

    # Reader diagnostics must not become rows in the operation-ID table.
    with (pin / 'koperation-ids.tsv').open('w') as output, \
            (raw / 'koperation-reader.log').open('w') as error:
        subprocess.run([str(ROOT / 'tools/componentizer/plan/koperation_image_ids.sh'),
                        str(pin / 'image.bzImage'), str(args.koperation_bindings)],
                       stdout=output, stderr=error, check=True)
    services = ('bpf_ebpfos_component_fault', 'ebpfos_component_typed_enter',
                'ebpfos_component_typed_exit', 'ebpfos_component_context_export',
                'ebpfos_component_context_free', 'bpf_ebpfos_component_pointer_result')
    with (pin / 'services.tsv').open('w') as output:
        output.write('service\tbtf_id\n')
        for name in services:
            value = subprocess.check_output([str(args.btf_id_tool),
                                             str(pin / 'vmlinux'), name], text=True)
            output.write(name + '\t' + value.strip() + '\n')
    btf = json.loads(subprocess.check_output([
        str(ROOT / 'kernel/tools/bpf/bpftool/bpftool'), '-j', 'btf', 'dump',
        'file', str(pin / 'vmlinux'), 'format', 'raw']))
    (pin / 'btf-kind-counts.json').write_text(json.dumps(
        dict(Counter(row['kind'] for row in btf['types'])), indent=2) + '\n')
    library = pin / 'libbpf-current-cc0b.a'
    if args.libbpf != library:
        shutil.copyfile(args.libbpf, library)
    run(['python3', LANE / 'repin-cohort.py', '--pin', pin, '--trace', raw / 'trace',
         '--inventory', pin / 'inventory/functions.tsv', '--kernel-commit',
         args.kernel_commit, '--out', raw / 'cohort', '--publish'], 'cohort-driver.log')
    for name in ('canonical.json', 'canonical-executed.tsv', 'trace-summary.json'):
        shutil.copyfile(raw / 'cohort' / name, pin / name)
    print((raw / 'cohort-driver.log').read_text(), flush=True)

    run(['sh', LANE / 'reload-pinned.sh', pin / 'image.bzImage', args.build,
         args.objects, pin / 'libbpf-current-cc0b.a', work / 'load',
         raw / 'current/load'], 'load-driver.log')
    report = ['python3', LANE / 'record-unified-round.py', '--build', args.build,
              '--checkpoint', '--stock-log', raw / 'current/load/guest-wire.log',
              '--revision', args.revision, '--cut-functions', args.cut_functions,
              '--cut-bindings', args.cut_bindings]
    previous = ['--previous', args.previous] if args.previous else []
    run([*report, '--canonical-manifest', args.canonical_manifest, *previous,
         '--out', raw / 'current/report'], 'control-report.log')
    run([*report, '--project-build', '--out', raw / 'projection/report'],
        'projection-report.log')
    print((raw / 'control-report.log').read_text(), flush=True)
    print((raw / 'projection-report.log').read_text(), flush=True)
    # Raw evidence and PVC inputs are retained; completed guest copies are redundant.
    for directory in (trace, features, work / 'load'):
        shutil.rmtree(directory)


if __name__ == '__main__':
    main()
