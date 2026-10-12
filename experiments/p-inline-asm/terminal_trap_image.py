#!/usr/bin/env python3
"""Guarded private family-image build, followed by a fixture-free relink."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--cache', type=Path, help='private object cache, never a canonical image')
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--pahole', type=Path, required=True)
parser.add_argument('--fixture-free', action='store_true')
parser.add_argument('--label', default='family-image')
args = parser.parse_args()
source = args.source.resolve(); output = args.output.resolve(); raw = args.out.resolve()
output.mkdir(parents=True, exist_ok=True); raw.mkdir(parents=True, exist_ok=True)
record = dict(source=str(source), fixture_free=args.fixture_free)
changed = {}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save():
    (raw / (args.label + '-command.json')).write_text(json.dumps(record, indent=2) + '\n')

def replace(relative, data):
    path = source / relative
    before = path.read_bytes() if path.exists() else None
    changed[relative] = (before, data)
    if before is not None:
        (raw / (args.label + '-before-' + path.name)).write_bytes(before)
    path.write_bytes(data)
    (raw / (args.label + '-used-' + path.name)).write_bytes(data)

if args.cache:
    cache = args.cache.resolve(); copied = size = 0; excluded = []
    for path in cache.rglob('*'):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(cache); name = str(relative)
        if ('vmlinux' in name or 'btf' in name.lower() or
            name.startswith(('arch/x86/boot/', 'arch/x86_64/boot/')) or name == 'System.map'):
            excluded.append(name); continue
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target); copied += 1; size += path.stat().st_size
    record.update(private_cache=str(cache), copied_files=copied,
                  copied_bytes=size, excluded_files=excluded)
try:
    for name in ('invalid_opcode.c', 'koperation_ud2_terminal.generated.h'):
        replace('kernel/ebpfos/' + name, (ROOT / 'kernel/kernel/ebpfos' / name).read_bytes())
    makefile = (ROOT / 'kernel/kernel/ebpfos/Makefile').read_bytes()
    if not args.fixture_free:
        for name in ('terminal_trap_driver.c', 'terminal_trap_harness.c', 'terminal_trap_context.h'):
            replace('kernel/ebpfos/' + name, (HERE / name).read_bytes())
        makefile += (b'\n# Private instruction-family diagnostic only.\n'
            b'obj-y += terminal_trap_driver.o terminal_trap_harness.o\n'
            b'CFLAGS_terminal_trap_driver.o += -DNATIVE_ORACLE\n')
    replace('kernel/ebpfos/Makefile', makefile)
    record['argv'] = ['make', '-C', str(source), 'O=' + str(output), 'LLVM=-18',
        'PAHOLE=' + str(args.pahole.resolve()), '-j4', 'bzImage']
    record['source_hashes'] = {relative: sha(source / relative) for relative in changed}
    save()
    with (raw / (args.label + '-build.log')).open('wb') as log:
        process = subprocess.run(record['argv'], stdout=log, stderr=subprocess.STDOUT)
    record['returncode'] = process.returncode
    process.check_returncode()
    image = output / 'arch/x86/boot/bzImage'
    record.update(image_path=str(image), image_sha256=sha(image),
        image_bytes=image.stat().st_size, vmlinux_sha256=sha(output / 'vmlinux'),
        config_sha256=sha(output / '.config'))
finally:
    restored = {}
    for relative, (before, used) in changed.items():
        path = source / relative
        # A concurrent edit must remain visible, rather than being overwritten.
        if not path.exists() or path.read_bytes() != used:
            restored[relative] = False; continue
        if before is None:
            path.unlink(); restored[relative] = not path.exists()
        else:
            path.write_bytes(before); restored[relative] = path.read_bytes() == before
    record['restored'] = restored
    save()
print(json.dumps(record, indent=2), flush=True)
