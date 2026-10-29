"""Admit and export a census in bounded build guests, then join its manifests."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from tools.aot.elf import ELF


def run(args):
    files = json.loads(args.files.read_text())
    plan = Path(files['image.tsv']).read_text().splitlines()
    args.output.mkdir(parents=True, exist_ok=True)
    args.run.mkdir(parents=True, exist_ok=True)
    native = ELF(args.native)
    sections = {name: section for _, name, section, _, _ in native.functions()}
    manifests, failures = {}, []
    for start in range(0, len(plan), args.batch_size):
        label = f'batch-{start // args.batch_size:03d}'
        folder = args.output/label
        folder.mkdir(exist_ok=True)
        lines = plan[start:start + args.batch_size]
        inputs = {}
        for line in lines:
            fields = line.split('\t')
            for name in (fields[0], fields[4]):
                if name != '-':
                    inputs[name] = files[name]
        (folder/'image.tsv').write_text('\n'.join(lines)+'\n')
        inputs['image.tsv'] = str((folder/'image.tsv').resolve())
        (folder/'files.json').write_text(json.dumps(inputs, indent=2)+'\n')
        command = [sys.executable, '-m', 'tools.aot.export', '--files', str(folder/'files.json'),
                   '--driver', str(args.driver), '--kernel-image', str(args.kernel_image),
                   '--run', str(args.run/label), '--output', str(folder/'objects'),
                   '--native', str(args.native), '--objtool', str(args.objtool),
                   '--config', str(args.config), '--source-config', str(args.source_config),
                   '--memory-mib', str(args.memory_mib), '--timeout-seconds', str(args.timeout_seconds)]
        if args.collect_only:
            command.append('--collect-only')
        (folder/('collect-command.json' if args.collect_only else 'command.json')).write_text(json.dumps(command)+'\n')
        log_name = label+('-collect.log' if args.collect_only else '.log')
        with (args.run/log_name).open('w') as stream:
            rc = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT).returncode
        if rc:
            failures.append(dict(batch=label, rc=rc))
        else:
            for entry in json.loads((folder/'objects/manifest.json').read_text()):
                # Native aliases share one body, even across guest batches.
                key = ('new', entry['function']) if entry.get('new') else sections[entry['function']]
                old = manifests.get(key)
                if old is None or (old['tier'] == 'trusted' and entry['tier'] == 'verified'):
                    manifests[key] = entry
        # Save the current build input after each completed guest. No failed
        # transport is relabelled as a compiler or verifier rejection.
        temporary = args.output/'manifest.json.new'
        temporary.write_text(json.dumps(list(manifests.values()), indent=2)+'\n')
        temporary.replace(args.output/'manifest.json')
        (args.output/'transport-failures.json').write_text(json.dumps(failures, indent=2)+'\n')
        print(label, 'complete' if not rc else 'transport failed', flush=True)
    if failures:
        raise RuntimeError('incomplete export guests; see transport-failures.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('files', 'driver', 'kernel-image', 'run', 'output', 'native', 'objtool',
                 'config', 'source-config'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--batch-size', type=int, default=2048)
    parser.add_argument('--memory-mib', type=int, default=4096)
    parser.add_argument('--timeout-seconds', type=int, default=1200)
    parser.add_argument('--collect-only', action='store_true')
    args = parser.parse_args()
    if min(args.batch_size, args.memory_mib, args.timeout_seconds) <= 0:
        parser.error('batch size, memory and timeout must be positive')
    run(args)


if __name__ == '__main__':
    main()
