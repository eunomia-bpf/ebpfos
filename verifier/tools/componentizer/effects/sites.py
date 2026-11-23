"""Standalone site evidence for changed versions; never publication/admission.

Replay uses retained loader maps and the existing verbose normal-load method.
Missing site evidence is open, including function-deduplicated option notes.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from tools.aot.prepare import combine_load_files
from tools.eval.whole_image.runtime_scopes import USE


def read(path):
    path = Path(path)
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_text())


def notes(log):
    """Associate emitted notes with the last *printed* instruction, not all uses.

    A is emitted once per subprogram. Startup/native-context notes can precede
    instruction history. Both distinctions survive in the output.
    """
    pc, instruction, source = None, None, None
    result = []
    for line_number, line in enumerate(log.splitlines(), 1):
        match = re.match(r'^(\d+):\s*\(([0-9a-fA-F]{2})\)\s*(.*)', line)
        if match:
            pc, instruction = int(match[1]), line
        if line.startswith(';'):
            source = line[1:].strip()
        match = USE.fullmatch(line)
        generic = re.search(r'relies on verifier option ([A-F])\b', line)
        retry = 'verifier option E' in line
        if match or generic or retry:
            result.append(dict(option=match[2] if match else generic[1] if generic else 'E',
                function=match[3] if match else None, subprogram=int(match[1]) if match else None,
                instruction_index=pc, printed_instruction=instruction, source_comment=source,
                log_line=line_number, note=line,
                attribution='last printed instruction; requires load/BTF correspondence' if pc is not None
                            else 'function/context note; instruction unrecorded',
                emitter_coverage='first use per subprogram' if match and match[2] == 'A'
                                 else 'emitted event; absence is not a per-site proof'))
    return result


def replay(config, tree, out, image, *, dry_run=False):
    """Data-only plan selection followed by unchanged export --verify-only."""
    requests = [dict(item, files=item['files'].replace('{tree}', str(tree)))
                for item in config['requests']]
    try:
        plans = combine_load_files(requests, out / image / 'inputs', dry_run=dry_run)
    except OSError as error:
        return dict(image=image, status='inputs_unavailable', reason=str(error), build=False,
                    producer=False, guest=False)
    commands = []
    for index, plan in enumerate(plans):
        folder = out / image / ('load-%03d' % index)
        command = [sys.executable, '-m', 'verifier.tools.componentizer.effects.site_load', '--verify-only', '--syscall-loader',
            '--verifier-log-level', '15', '--files', plan['files'],
            '--driver', str(tree / 'inputs/exporter/image_export'),
            '--kernel-image', str(tree / ('inputs/' + image + '.bzImage')),
            '--run', str(folder / 'guest'), '--output', str(folder / 'verdict'),
            '--native', str(tree / 'inputs/native.o'),
            '--objtool', str(tree / 'build/tools/objtool/objtool'),
            '--config', str(tree / 'kernel.config'), '--source-config', str(tree / 'kernel.config'),
            '--memory-mib', '6144', '--cpus', '4', '--load-jobs', '4', '--load-cpu-seconds', '60']
        record = dict(plan, argv=command, build=False, producer=False, attach=False)
        if not dry_run:
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / 'worker.log').open('w') as log:
                record['returncode'] = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
        commands.append(record)
    result = dict(image=image, plans=commands, dry_run=dry_run, build=False, producer=False,
                  boundary='same retained objects; normal verify-only requests, no program execution')
    if not dry_run:
        (out / image / 'replay.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def collect(out):
    reports = []
    for replay_path in sorted(Path(out).glob('*/replay.json')):
        replay_ = read(replay_path)
        for plan in replay_['plans']:
            origins = read(plan['origins'])
            destination = Path(plan['argv'][plan['argv'].index('--output') + 1])
            verdicts = read(destination / 'verifications.json')
            by_key = {(r['object'], r['program'], r['function']): r for r in verdicts}
            for origin in origins:
                verdict = by_key.get((origin['object'], origin['program'], origin['function']), {})
                reports.append(dict(id=origin['id'], image=replay_['image'], origin=origin,
                    verdict_file=str(destination / 'verifications.json'),
                    verdict=verdict.get('status', 'incomplete'), load_error=verdict.get('load_error'),
                    log_level=verdict.get('log_level'), log_truncated=verdict.get('log_truncated', True),
                    notes=notes(verdict.get('diagnostic', '')),
                    site_coverage='emitted notes only; A notes are subprogram-deduplicated'))
    return dict(report_only=True, versions=reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['replay', 'collect'])
    parser.add_argument('--config', type=Path)
    parser.add_argument('--tree', type=Path, default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--image', choices=['native', 'aot'], default='aot')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.action == 'replay':
        result = replay(read(args.config), args.tree.resolve(), args.out.resolve(), args.image, dry_run=args.dry_run)
    else:
        result = collect(args.out)
        (args.out / 'notes.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
