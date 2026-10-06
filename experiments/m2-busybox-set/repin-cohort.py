#!/usr/bin/env python3
"""Join a lossless KVM trace to the matching C++ IR inventory and publish inputs."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import subprocess

from analyze import category, extract_trace, trace_entries
from canonical import LANE, digest


def archive_previous(lane, previous):
    # A kernel commit can have several distinct traces and native toolchains.
    archive = lane / 'cohorts' / f"{previous['count']}-{previous['cohort']}"
    archive.mkdir(parents=True, exist_ok=True)
    for filename in ('canonical.json', 'canonical-executed.tsv'):
        shutil.copyfile(lane / filename, archive / filename)


def publish_status(lane, manifest):
    """Update the input paragraph without changing measured execution results."""
    status = lane / 'STATUS.md'
    if not status.exists():
        return
    lines = status.read_text().splitlines()
    intro = (f"**Canonical cohort:** {manifest['count']:,} executed functions /"
             f"{manifest['trace_events']:,} events; committed Linux "
             f"`{manifest['kernel_gitlink'][:9]}`. [Table](canonical-executed.tsv), "
             "[inputs](canonical.json): "
             f"`{Path(manifest['image']).parent}/` retains matching image/IR/map/ELF/BTF/config "
             "and lossless four-vCPU/2GiB trace. Previous cohorts are historical; "
             "the latest completed execution below may use a previous cohort.")
    for index, line in enumerate(lines):
        if line.startswith('**Canonical cohort:**'):
            lines[index] = intro
            status.write_text('\n'.join(lines) + '\n')
            return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pin', type=Path, required=True)
    parser.add_argument('--trace', type=Path, required=True)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--kernel-commit', required=True)
    parser.add_argument('--native-addresses', type=Path,
                        help='C++ matching-image symbol inventory to retain on the PVC')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    pin, raw = args.pin.resolve(), args.trace.resolve()
    extract_trace(raw / 'console.log', raw / 'trace.txt')
    events, names, cpus = trace_entries(raw / 'console.log', raw / 'trace.txt')
    if (raw / 'image.sha256').read_text().split()[0] != digest(pin / 'image.bzImage'):
        raise RuntimeError('trace image differs from pinned image')
    inventory = {}
    with args.inventory.open() as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            if row['function'] in inventory:
                raise RuntimeError('ambiguous IR definition: ' + row['function'])
            inventory[row['function']] = row
    counts = Counter()
    for key, count in events.items():
        counts[names[key]] += count
    unjoined = sorted(counts.keys() - inventory.keys())
    if unjoined:
        raise RuntimeError('executed functions absent from matching IR: ' + str(unjoined))
    shutil.copyfile(raw / 'trace.txt', pin / 'trace.txt')
    args.out.mkdir(parents=True, exist_ok=True)
    if args.native_addresses:
        shutil.copyfile(args.native_addresses, pin / 'native-symbols.tsv')
    table = args.out / 'canonical-executed.tsv'
    with table.open('w', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(('function', 'events', 'source', 'subsystem', 'first_failure', 'join'))
        for name in sorted(counts):
            source = inventory[name]['source']
            writer.writerow((name, counts[name], source, category(source), '', 'exact'))
    fields = {'image': 'image.bzImage', 'ir': 'linked-ir.bc', 'vmlinux': 'vmlinux',
              'system_map': 'System.map', 'linker_map': 'linker.map', 'btf': 'vmlinux.btf',
              'config': 'kernel.config', 'feature_bits': 'feature-bits.tsv',
              'native_addresses': 'native-addresses.tsv', 'koperation_ids': 'koperation-ids.tsv',
              'libbpf_static': 'libbpf-current-cc0b.a'}
    if (pin / 'native-symbols.tsv').exists():
        fields['native_addresses'] = 'native-symbols.tsv'
    if (pin / 'p-source-table.tsv').exists():
        fields['compiler_rule_table'] = 'p-source-table.tsv'
    manifest = {'cohort': pin.name, 'functions': table.name, 'count': len(counts),
                'trace_events': sum(counts.values()), 'trace': str(pin / 'trace.txt'),
                'kernel_gitlink': args.kernel_commit,
                'clang': subprocess.check_output(['clang', '--version'], text=True).splitlines()[0]}
    for field, filename in fields.items():
        path = pin / filename
        manifest[field] = str(path)
        manifest[field + '_sha256'] = digest(path)
    manifest['libbpf_sha256'] = manifest['libbpf_static_sha256']
    (args.out / 'canonical.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (args.out / 'trace-summary.json').write_text(json.dumps({
        'functions': len(counts), 'trace_events': sum(counts.values()),
        'cpu_entries': cpus, 'unmatched': unjoined, 'overruns': 0, 'dropped': 0}, indent=2) + '\n')
    if args.publish:
        previous = json.loads((LANE / 'canonical.json').read_text())
        if previous['cohort'] != manifest['cohort']:
            archive_previous(LANE, previous)
        for filename in ('canonical.json', 'canonical-executed.tsv'):
            shutil.copyfile(args.out / filename, LANE / filename)
        publish_status(LANE, manifest)
    print(f"cohort={len(counts)} calls={sum(counts.values())} pin={pin}")


if __name__ == '__main__':
    main()
