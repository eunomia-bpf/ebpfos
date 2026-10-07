#!/usr/bin/env python3
"""Apply the full-barrier compiler rule to canonical IR without copying it."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--before-plugin', type=Path)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    source, plugin, work, out = (getattr(args, name).resolve()
        for name in ('input', 'plugin', 'work', 'out'))
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(label, argv):
        argv = list(map(str, argv))
        entry = {'label': label, 'argv': argv}
        commands.append(entry)
        start = time.monotonic()
        with (out / (label + '.log')).open('w') as log:
            status = subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
        entry.update(returncode=status, seconds=time.monotonic() - start)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if status:
            raise subprocess.CalledProcessError(status, argv)

    def lower(label, selected_plugin):
        early, late = work / (label + '-early.bc'), work / (label + '-late.bc')
        command(label + '-early', ['opt-18', '-load-pass-plugin', selected_plugin,
            '-passes=ebpfos-hardware-fences,verify', source, '-o', early])
        command(label + '-late', ['opt-18', '-load-pass-plugin', selected_plugin,
            '-passes=ebpfos-bpf-fences,verify', early, '-o', late])
        return early, late

    before = lower('before', args.before_plugin.resolve()) if args.before_plugin else None
    after = lower('after', plugin)
    early = (out / 'after-early.log').read_text()
    late = (out / 'after-late.log').read_text()
    scanned = int(re.search(r'functions_scanned=(\d+)', early)[1])
    counts = collections.Counter(re.findall(r'^hardware_full_fence (.+)$', early, re.M))
    late_counts = {name: int(count) for name, count in re.findall(
        r'^bpf_full_fence_function (.+) sites=(\d+) scratch_bytes=4$', late, re.M)}
    with (out / 'functions.tsv').open('w') as table:
        table.write('function\tx86_barriers\tbpf_exchanges\tscratch_bytes\n')
        for name in sorted(counts.keys() | late_counts.keys()):
            table.write(f'{name}\t{counts[name]}\t{late_counts.get(name, 0)}\t4\n')
    summary = {'functions_scanned': scanned, 'x86_barriers_lowered': sum(counts.values()),
        'functions_with_x86_barriers': len(counts), 'bpf_full_exchanges': sum(late_counts.values()),
        'functions_with_bpf_exchanges': len(late_counts), 'scratch_bytes': 4 * len(late_counts),
        'max_barriers_in_one_function': max(late_counts.values(), default=0),
        'newly_admitted_functions': None, 'stock_admission_run': False,
        'source_ir': str(source), 'source_ir_sha256': digest(source),
        'plugin_sha256': digest(plugin)}
    if before:
        assert digest(before[0]) == digest(after[0]), 'Assembly classification changed'
        previous = (out / 'before-late.log').read_text()
        old_count = int(re.search(r'bpf_full_fences lowered=(\d+)', previous)[1])
        assert old_count == summary['bpf_full_exchanges'], 'Source fence count changed'
        summary.update({'early_ir_byte_identical': True,
            'previous_scratch_bytes': 4 * old_count,
            'scratch_bytes_saved': 4 * old_count - summary['scratch_bytes']})
    for path in [ROOT / 'tools/componentizer/idioms/hardware_fences.cpp',
                 ROOT / 'tools/componentizer/plan/asm_lifter.h', Path(__file__).resolve()]:
        shutil.copy2(path, out / path.name)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
