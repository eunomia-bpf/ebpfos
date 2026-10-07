#!/usr/bin/env python3
"""Build and run the entire assembly-file batch, keeping only small outputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shlex
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--build', type=Path, default=ROOT/'.build/p-asm-batch')
parser.add_argument('--image-archive', type=Path, default=ROOT/'results/p-asm-files-20261007.tar.gz')
parser.add_argument('--image-member', default='p-asm-files-20261007/image.elf')
parser.add_argument('--check-pass', action='store_true', help='also verify the in-memory WK pass over the whole original module')
args = parser.parse_args()
args.out = args.out.resolve(); args.build = args.build.resolve()
args.out.mkdir(parents=True, exist_ok=True); args.build.mkdir(parents=True, exist_ok=True)
commands = []


def invoke(command, log, **kwargs):
    commands.append(shlex.join(map(str, command)))
    with log.open('wb') as stream:
        subprocess.run(list(map(str, command)), cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                       check=True, **kwargs)


flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                          '--libs', 'all', '--system-libs'], text=True))
source = ROOT/'tools/componentizer/plan/asm_file_batch.cpp'
compile_jobs = [(['clang++-18', '-O2', source, *flags, '-o', args.build/'batch'], args.out/'build.log'),
                (['clang++-18', '-O2', '-shared', '-fPIC', '-DEBPFOS_ASM_BATCH_PLUGIN', source,
                  *flags, '-o', args.build/'batch.so'], args.out/'plugin-build.log')]
try:
    with ThreadPoolExecutor(max_workers=2) as pool:
        for future in [pool.submit(invoke, command, log) for command, log in compile_jobs]: future.result()
    invoke(['python3', ROOT/'experiments/p-asm-files/prepare-batch.py', '--out', args.out/'catalog.json'],
           args.out/'prepare.log')
    with tarfile.open(args.image_archive) as archive:
        image = archive.extractfile(args.image_member).read()
    command = [args.build/'batch', CANONICAL/'linked-ir.bc', args.out/'catalog.json',
               CANONICAL/'feature-bits.tsv', '-', args.out/'assembly.bc', args.out/'report.json']
    invoke(command, args.out/'batch.log', input=image)
    if args.check_pass:
        import os
        env = dict(os.environ, EBPFOS_ASM_FILES_CATALOG=str(args.out/'catalog.json'),
                   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),
                   EBPFOS_ASM_FILES_IMAGE='-', EBPFOS_ASM_FILES_REPORT=str(args.out/'pass-report.json'))
        invoke(['opt-18', '-load-pass-plugin', args.build/'batch.so',
                '-passes=ebpfos-asm-file-batch,verify', '-disable-output', CANONICAL/'linked-ir.bc'],
               args.out/'pass.log', input=image, env=env)
        cli = json.loads((args.out/'report.json').read_text())
        plugin = json.loads((args.out/'pass-report.json').read_text())
        assert cli == plugin, 'standalone batch and WK module pass disagree'
    report = json.loads((args.out/'report.json').read_text())
    print(f"{report['selected']} rows: {report['lifted']} lifted, "
          f"{report['assembly_aliases']} aliases, {report['unavailable']} unavailable")
finally:
    (args.out/'commands.txt').write_text('\n'.join(commands) + '\n')
    # The archive contains catalog metadata, small assembly IR and logs only.
    archive_path = args.out.with_name(args.out.name + '.tar.gz')
    with tarfile.open(archive_path, 'w:gz') as archive:
        archive.add(args.out, arcname=args.out.name)
