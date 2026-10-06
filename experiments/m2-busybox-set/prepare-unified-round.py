#!/usr/bin/env python3
"""Record a committed unified recipe, reusing one owned native build tree."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def prepare(args):
    raw, work, compiler, native = (
        path.resolve() for path in (args.out, args.work, args.compiler, args.native_work))
    raw.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    native.mkdir(parents=True, exist_ok=True)
    # Snapshot the cohort before compiling tools; another lane may publish a pin.
    manifest = json.loads(args.canonical_manifest.read_text())
    inputs = raw / 'inputs'
    inputs.mkdir(exist_ok=True)
    shutil.copyfile(args.canonical_manifest.parent / manifest['functions'], inputs / 'cohort.tsv')
    manifest['functions'] = 'cohort.tsv'
    frozen = inputs / 'canonical.json'
    frozen.write_text(json.dumps(manifest, indent=2) + '\n')
    alias = work / 'native'
    if alias.exists() and alias.resolve() != native:
        raise ValueError(f'{alias} already uses {alias.resolve()}, not {native}')
    if not alias.exists():
        alias.symlink_to(native, target_is_directory=True)
    # refresh-pin.py calls its output "build"; the production driver calls it
    # "kernel-build". Alias the same directory rather than copying Kbuild.
    if (native / 'build').is_dir() and not (native / 'kernel-build').exists():
        (native / 'kernel-build').symlink_to('build', target_is_directory=True)
    marker = native / 'kernel-revision.txt'
    if not marker.exists() and (native / 'gitlink.txt').is_file():
        shutil.copyfile(native / 'gitlink.txt', marker)
    revision = subprocess.check_output(
        ['git', 'rev-parse', args.revision], cwd=ROOT, text=True).strip()
    config = compiler / 'config.json'
    encoder = Path(manifest['image']).parent / 'native-encoder/pahole'
    commands = [
        ['prepare', ['python3', str(ROOT / 'runtime/prepare_unified.py'),
                     '--build', str(compiler), '--output', str(config),
                     '--canonical-manifest', str(frozen), '--revision', revision,
                     '--native-var-revision', revision,
                     *(['--pahole', str(encoder)] if encoder.is_file() else []),
                     '--build-cut-authority', '--keep-native-cut',
                     *(['--argument-write-contracts']
                       if getattr(args, 'argument_write_contracts', False) else []),
                     '--entry-mode', 'typed-export', '--program-type', 'TRACING',
                     '--jobs', '4']],
        ['round', ['python3', str(ROOT / 'runtime/run_native_round.py'),
                   '--config', str(config), '--work', str(work), '--out', str(raw)]],
        ['report', ['python3', str(ROOT / 'experiments/m2-busybox-set/record-unified-round.py'),
                    '--build', str(raw / 'build.tsv'),
                    '--stock-loads', str(raw / 'stock-loads.tsv'),
                    '--stock-log', str(raw / 'guest.log'),
                    '--guest-log', str(raw / 'composed/guest.log'),
                    '--canonical-manifest', str(frozen), '--revision', revision,
                    '--cut-functions', str(work / 'unified/units/functions.tsv'),
                    '--cut-bindings', str(work / 'unified/units/bindings.tsv'),
                    '--out', str(raw / 'report'), '--publish']],
    ]
    (raw / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    return {'commands': str(raw / 'commands.json'), 'revision': revision,
            'cohort': manifest['cohort'], 'native_work': str(native)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--native-work', type=Path, required=True)
    parser.add_argument('--canonical-manifest', type=Path,
                        default=ROOT / 'experiments/m2-busybox-set/canonical.json')
    parser.add_argument('--argument-write-contracts', action='store_true',
                        help='measure U bounded scalar native-import contracts')
    print(json.dumps(prepare(parser.parse_args())))
