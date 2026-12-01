#!/usr/bin/env python3
"""Small constant program around Linux bootstrap and timekeeping in KVM."""
import argparse
import csv
import difflib
import gzip
import importlib.util
import json
import re
import shutil
import subprocess
import tarfile
import io
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
spec = importlib.util.spec_from_file_location('px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)
STAGES = ('after_irqs', 'after_timekeeping', 'before_timekeeping',
          'after_rcu', 'after_sched', 'after_poking', 'after_mm')


def extract_run(out):
    rows = []
    for stage in STAGES:
        path = out / stage / 'linux-console.log.gz'
        if not path.exists():
            continue
        text = gzip.decompress(path.read_bytes()).decode(errors='replace')
        component = ''
        for line in text.splitlines():
            match = re.search(r'PX3_EARLY_(BEGIN|STEP|RESULT|RELEASE) ', line)
            if match:
                fields = dict(re.findall(r'(\w+)=([\w-]+)', line[match.end():]))
                if match[1] == 'STEP':
                    component = fields['component']
                rows.append(dict(run=out.name, stage=stage, record=match[1].lower(), **{k:v for k,v in fields.items() if k != 'stage'}))
            elif 'processed ' in line and 'PX3_EARLY_VERIFIER:' in line:
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', line)
                if match:
                    rows.append(dict(run=out.name, stage=stage, record='verifier', component=component, processed=match[1], limit=match[2]))
            elif 'BUG: kernel' in line or 'Kernel panic - not syncing:' in line or 'RIP: ' in line:
                rows.append(dict(run=out.name, stage=stage, record='failure', detail=line.strip()))
        rows.append(dict(run=out.name, stage=stage, record='boot', exit='0' if 'PX3_EXIT=0' in text else 'failed'))
    if (out / 'error.txt.gz').exists():
        detail = gzip.decompress((out / 'error.txt.gz').read_bytes()).decode().strip()
        log = gzip.decompress((out / 'build.log.gz').read_bytes()).decode(errors='replace')
        errors = [line.strip() for line in log.splitlines() if ': error:' in line]
        rows.append(dict(run=out.name, stage='', record='host_error', detail=' | '.join(errors) if errors else detail))
    return rows


def extract(out):
    runs = sorted(out.parent.glob('px3-bootstrap-before-scheduler-*'))
    target = HERE / 'key-data.csv'
    present = {run.name for run in runs}
    rows = []
    if target.exists():
        with target.open(newline='') as stream:
            rows = [row for row in csv.DictReader(stream) if row['run'] not in present]
    for run in runs:
        rows.extend(extract_run(run))
    fields = ['run','stage','record','component','phase','error','value','jited','jit_bytes','verified','bad_error','pid','online','irq_disabled','slab','preempt','gfp','preempt_delta','irq_changed','put','processed','limit','exit','detail']
    with target.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print('key-data:', len(rows), 'rows', target.stat().st_size, 'bytes', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--config', type=Path, default=ROOT / '.build/px3-bootstrap-loader-20261010-01/build/.config')
    parser.add_argument('--reuse-build', type=Path, help="reuse only this prototype's own native build scratch")
    parser.add_argument('--stages', nargs='+', choices=STAGES,
                        default=list(STAGES))
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = args.reuse_build.resolve() if args.reuse_build else ROOT / '.build' / out.name
    commands = []

    def run(argv):
        argv = list(map(str, argv))
        commands.append(argv)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        print('running:', ' '.join(argv), flush=True)
        with gzip.open(out / 'build.log.gz', 'ab') as log:
            process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            while chunk := process.stdout.read(65536):
                log.write(chunk)
            status = process.wait()
        if status:
            raise subprocess.CalledProcessError(status, argv)

    def overlay(path, text):
        if not path.is_symlink() and path.exists() and path.read_text() == text:
            return
        if path.is_symlink():
            path.unlink()
        path.write_text(text)

    try:
        if not args.reuse_build:
            work.mkdir(exist_ok=False)
        source, build = work / 'source', work / 'build'
        if not args.reuse_build:
            source.mkdir(); build.mkdir()
        # Link the native test source in place, replacing only our small carrier
        # and observation sites. Canonical IR, BTF and images are never copied.
        for entry in (ROOT / 'kernel').iterdir():
            if args.reuse_build:
                break
            if entry.name == '.git':
                continue
            if entry.name in ('kernel', 'init'):
                target = source / entry.name
                target.mkdir()
                for child in entry.iterdir():
                    if entry.name == 'kernel' and child.name == 'bpf':
                        directory = target / 'bpf'; directory.mkdir()
                        for leaf in child.iterdir():
                            (directory / leaf.name).symlink_to(leaf, target_is_directory=leaf.is_dir())
                    else:
                        (target / child.name).symlink_to(child, target_is_directory=child.is_dir())
            else:
                (source / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
        # A live source symlink saw another task's header mid-edit and Clang
        # crashed. Keep those observed mutable files at the pinned commit in
        # our own overlay, leaving the other task's working files untouched.
        pinned_files = ('include/linux/bpf.h', 'include/linux/bpf_types.h',
                        'include/uapi/linux/bpf.h', 'kernel/bpf/btf.c',
                        'kernel/bpf/syscall.c', 'kernel/bpf/verifier.c',
                        'kernel/ebpfos/Makefile')
        frozen = io.BytesIO()
        with tarfile.open(fileobj=frozen, mode='w:gz') as archive:
            for relative in pinned_files:
                parent = source
                for part in Path(relative).parts[:-1]:
                    parent = parent / part
                    if parent.is_symlink():
                        original_directory = parent.resolve()
                        parent.unlink(); parent.mkdir()
                        for child in original_directory.iterdir():
                            (parent / child.name).symlink_to(child, target_is_directory=child.is_dir())
                content = subprocess.check_output(['git', '-C', ROOT / 'kernel', 'show', '286c34d8b17eef102e5e6f235f85dc34032fb309:' + relative])
                overlay(source / relative, content.decode())
                entry = tarfile.TarInfo(relative); entry.size = len(content)
                archive.addfile(entry, io.BytesIO(content))
        (out / 'pinned-source-files.tar.gz').write_bytes(frozen.getvalue())
        header = []
        for name, flags in [('good', []), ('bad', ['-DBAD_POINTER'])]:
            obj, binary = work / (name + '.o'), work / (name + '.bin')
            run(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', *flags, '-c', HERE / 'component.c', '-o', obj])
            run(['llvm-objcopy-18', '--dump-section', f'socket={binary}', obj])
            code = binary.read_bytes()
            header.append('static const unsigned char ' + name + '_code[] __aligned(8) = {' + ','.join(hex(x) for x in code) + '};\n')
            for label, content in [('object.o', obj.read_bytes()), ('bytecode.bin', code), ('disassembly.txt', subprocess.check_output(['llvm-objdump-18', '-dr', obj]))]:
                (out / f'{name}-{label}.gz').write_bytes(gzip.compress(content))
        overlay(source / 'kernel/component-bytes.h', ''.join(header))
        if not (source / 'kernel/px3_early_boot_probe.c').exists():
            (source / 'kernel/px3_early_boot_probe.c').symlink_to(HERE / 'probe.c')
        overlay(source / 'kernel/Makefile', (ROOT / 'kernel/kernel/Makefile').read_text() + '\nobj-y += px3_early_boot_probe.o\n')
        original = (ROOT / 'kernel/init/main.c').read_text()
        declaration_site = 'asmlinkage __visible __init __no_sanitize_address __noreturn __no_stack_protector\nvoid start_kernel(void)'
        if original.count(declaration_site) != 1:
            raise RuntimeError('start_kernel declaration location changed')
        modified = original.replace(declaration_site, 'void __init px3_early_boot_probe(const char *stage);\n\n' + declaration_site)
        for call, stage in [('mm_core_init', 'after_mm'), ('poking_init', 'after_poking'), ('sched_init', 'after_sched'), ('rcu_init', 'after_rcu')]:
            needle = '\t' + call + '();\n'
            if original.count(needle) != 1:
                raise RuntimeError('bootstrap hook location changed: ' + call)
            modified = modified.replace(needle, needle + '\tpx3_early_boot_probe("' + stage + '");\n')
        needle = '\ttimekeeping_init();\n'
        if original.count(needle) != 1:
            raise RuntimeError('timekeeping hook location changed')
        modified = modified.replace(needle, '\tpx3_early_boot_probe("before_timekeeping");\n' + needle + '\tpx3_early_boot_probe("after_timekeeping");\n')
        needle = '\tearly_boot_irqs_disabled = false;\n\tlocal_irq_enable();\n'
        if original.count(needle) != 1:
            raise RuntimeError('IRQ enable hook location changed')
        modified = modified.replace(needle, needle + '\tpx3_early_boot_probe("after_irqs");\n')
        overlay(source / 'init/main.c', modified)
        original = (ROOT / 'kernel/kernel/bpf/log.c').read_text()
        needle = '\tn = vscnprintf(log->kbuf, BPF_VERIFIER_TMP_LOG_SIZE, fmt, args);\n'
        if original.count(needle) != 1:
            raise RuntimeError('verifier formatter location changed')
        overlay(source / 'kernel/bpf/log.c', original.replace(needle, needle + '\tif (log->level == BPF_LOG_LEVEL1 && !log->ubuf)\n\t\tpr_info("PX3_EARLY_VERIFIER: %s%s", log->kbuf,\n\t\t\tn > 0 && log->kbuf[n - 1] == \'\\n\' ? "" : "\\n");\n'))
        patch = []
        for name in ('init/main.c', 'kernel/Makefile', 'kernel/bpf/log.c'):
            patch.extend(difflib.unified_diff((ROOT / 'kernel' / name).read_text().splitlines(keepends=True), (source / name).read_text().splitlines(keepends=True), fromfile='a/' + name, tofile='b/' + name))
        (out / 'native-overlay.patch.gz').write_bytes(gzip.compress(''.join(patch).encode()))
        for name, path in [('probe.c', HERE / 'probe.c'), ('component-bytes.h', source / 'kernel/component-bytes.h')]:
            (out / (name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))
        shutil.copy2(args.config, build / '.config')
        run([ROOT / 'kernel/scripts/config', '--file', build / '.config', '-d', 'EBPFOS', '-d', 'EBPFOS_KOPERATION', '-d', 'LTO_CLANG_FULL', '-d', 'LTO_CLANG_THIN', '-e', 'LTO_NONE', '-d', 'DEBUG_INFO_BTF', '-d', 'DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT', '-e', 'DEBUG_INFO_NONE', '--set-str', 'LOCALVERSION', '-px3-boot-early'])
        make = ['make', '-s', '-C', source, 'O=' + str(build), 'LLVM=-18', '-j2']
        run([*make, 'olddefconfig'])
        (out / 'config.gz').write_bytes(gzip.compress((build / '.config').read_bytes()))
        run(['clang-18', '--version']); run(['ld.lld-18', '--version']); run(['qemu-system-x86_64', '--version'])
        run(['git', '-C', ROOT / 'kernel', 'rev-parse', 'HEAD']); run(['git', '-C', ROOT / 'kernel', 'diff'])
        run([*make, 'init/main.o', 'kernel/px3_early_boot_probe.o'])
        run([*make, 'bzImage'])
        outcomes = {}
        for stage in args.stages:
            directory = out / stage; directory.mkdir()
            print('KVM stage:', stage, flush=True)
            try:
                text = guest.linux_guest(directory, build / 'arch/x86/boot/bzImage', {}, '/bin/busybox true', append='px3_stage=' + stage + ' earlycon=uart8250,io,0x3f8,115200 loglevel=7 panic=1', cpus=4)
                outcomes[stage] = 'booted'
            except RuntimeError as error:
                outcomes[stage] = str(error)
            finally:
                summary = directory / 'linux-summary.txt'
                if summary.exists():
                    summary.with_suffix('.txt.gz').write_bytes(gzip.compress(summary.read_bytes()))
                    summary.unlink()
            (out / 'outcomes.json').write_text(json.dumps(outcomes, indent=2) + '\n')
        print(json.dumps(outcomes), flush=True)
    except Exception as error:
        (out / 'error.txt.gz').write_bytes(gzip.compress(repr(error).encode() + b'\n'))
        raise
    finally:
        extract(out)


if __name__ == '__main__':
    main()
