#!/usr/bin/env python3
"""Build and run the entire assembly-file batch, keeping only small outputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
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
parser.add_argument('--kop-bindings-plugin', type=Path, help='reuse WK\'s image descriptor-binding plugin; otherwise build it')
args = parser.parse_args()
args.out = args.out.resolve(); args.build = args.build.resolve()
args.out.mkdir(parents=True, exist_ok=True); args.build.mkdir(parents=True, exist_ok=True)
bindings = args.kop_bindings_plugin.resolve() if args.kop_bindings_plugin else args.build/'kop-bindings.so'
env = dict(os.environ, EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'))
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
if not args.kop_bindings_plugin:
    compile_jobs.append((['clang++-18', '-O2', '-shared', '-fPIC', '-Wl,-z,defs',
        '-I', ROOT/'kernel/tools/lib', '-I', ROOT/'kernel/tools/include',
        ROOT/'tools/componentizer/idioms/koperation_bindings.cpp', *flags,
        '-l:libbpf.so.1', '-lelf', '-lz', '-lzstd', '-o', bindings], args.out/'bindings-build.log'))
try:
    with ThreadPoolExecutor(max_workers=2) as pool:
        for future in [pool.submit(invoke, command, log) for command, log in compile_jobs]: future.result()
    invoke(['python3', ROOT/'experiments/p-asm-files/prepare-batch.py', '--out', args.out/'catalog.json'],
           args.out/'prepare.log')
    with tarfile.open(args.image_archive) as archive:
        image = archive.extractfile(args.image_member).read()
    command = [args.build/'batch', CANONICAL/'linked-ir.bc', args.out/'catalog.json',
               CANONICAL/'feature-bits.tsv', '-', args.out/'assembly.bc', args.out/'report.json',
               '--kop-bindings-plugin', bindings]
    invoke(command, args.out/'batch.log', input=image, env=env)
    if args.check_pass:
        env = dict(env, EBPFOS_ASM_FILES_CATALOG=str(args.out/'catalog.json'),
                   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),
                   EBPFOS_ASM_FILES_IMAGE='-', EBPFOS_ASM_FILES_REPORT=str(args.out/'pass-report.json'),
                   EBPFOS_ASM_FILES_OVERLAY=str(args.out/'pass-assembly.bc'))
        invoke(['opt-18', '-load-pass-plugin', bindings, '-load-pass-plugin', args.build/'batch.so',
                '-passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify', '-disable-output', CANONICAL/'linked-ir.bc'],
               args.out/'pass.log', input=image, env=env)
        cli = json.loads((args.out/'report.json').read_text())
        plugin = json.loads((args.out/'pass-report.json').read_text())
        assert cli == plugin, 'standalone batch and WK module pass disagree'
        assert (args.out/'assembly.bc').read_bytes() == (args.out/'pass-assembly.bc').read_bytes(), \
            'standalone batch and WK module pass emit different bodies'
    report = json.loads((args.out/'report.json').read_text())
    print(f"{report['selected']} rows: {report['lifted']} image definitions, "
          f"{report.get('caller_variants',0)} call-context definitions, "
          f"{report['assembly_aliases']} aliases, {report['unavailable']} unavailable")
finally:
    (args.out/'commands.txt').write_text('\n'.join(commands) + '\n')
    # The archive contains catalog metadata, small assembly IR and logs only.
    archive_path = args.out.with_name(args.out.name + '.tar.gz')
    with tarfile.open(archive_path, 'w:gz') as archive:
        archive.add(args.out, arcname=args.out.name)
