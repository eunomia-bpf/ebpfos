#!/usr/bin/env python3
"""One native BTF-enabled test kernel, four tiny components, one KVM boot."""
import argparse
import difflib
import gzip
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
spec = importlib.util.spec_from_file_location(
    'px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--config', type=Path, default=ROOT /
                        '.build/p-rdmsr-admission-20261009/.config')
    parser.add_argument('--reuse-build', type=Path,
                        help="reuse only this prototype's own build scratch")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = args.reuse_build.resolve() if args.reuse_build else ROOT / '.build' / out.name
    source, build = work / 'source', work / 'build'
    if not args.reuse_build:
        work.mkdir(exist_ok=False)
        source.mkdir()
        build.mkdir()
    commands = []

    def run(argv):
        argv = list(map(str, argv))
        commands.append(argv)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        with gzip.open(out / 'build.log.gz', 'ab') as log:
            process = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT)
            while chunk := process.stdout.read(65536):
                log.write(chunk)
            status = process.wait()
        if status:
            raise subprocess.CalledProcessError(status, argv)

    def overlay(path, text):
        if path.exists() and path.read_text() == text:
            return
        if path.is_symlink():
            path.unlink()
        path.write_text(text)

    if not args.reuse_build:
        for entry in (ROOT / 'kernel').iterdir():
            if entry.name == '.git':
                continue
            if entry.name in ('kernel', 'init'):
                target = source / entry.name
                target.mkdir()
                for child in entry.iterdir():
                    if entry.name == 'kernel' and child.name == 'bpf':
                        bpf_dir = target / 'bpf'
                        bpf_dir.mkdir()
                        for leaf in child.iterdir():
                            (bpf_dir / leaf.name).symlink_to(
                                leaf, target_is_directory=leaf.is_dir())
                    else:
                        (target / child.name).symlink_to(
                            child, target_is_directory=child.is_dir())
            else:
                (source / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())

    header = []
    names = [('constant', []), ('pair', ['-DPAIR']),
             ('unlock', ['-DUNLOCK']), ('leak', ['-DLEAK'])]
    for name, flags in names:
        obj, binary = work / (name + '.o'), work / (name + '.bin')
        run(['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', *flags,
             '-c', HERE / 'component.c', '-o', obj])
        run(['llvm-objcopy-18', '--dump-section', f'socket={binary}', obj])
        run(['llvm-objdump-18', '-dr', obj])
        reloc_text = subprocess.check_output(
            ['llvm-readelf-18', '-r', '--wide', obj], text=True)
        (out / (name + '-relocations.txt.gz')).write_bytes(
            gzip.compress(reloc_text.encode()))
        code = binary.read_bytes()
        (out / (name + '-bytecode.bin.gz')).write_bytes(gzip.compress(code))
        relocs = []
        symbols = {'bpf_rcu_read_lock': 0, 'bpf_rcu_read_unlock': 1}
        for line in reloc_text.splitlines():
            match = re.match(r'\s*([0-9a-f]+)\s+\S+\s+R_BPF_64_32\s+\S+\s+(\w+)', line)
            if match:
                offset = int(match[1], 16)
                symbol = symbols[match[2]]
                if offset % 8 or offset + 8 > len(code) or code[offset] != 0x85:
                    raise RuntimeError('invalid call relocation: ' + line)
                relocs.append((offset // 8, symbol))
        header.append('static const unsigned char ' + name + '_code[] '
                      '__aligned(8) = {' + ','.join(hex(x) for x in code) + '};\n')
        header.append('static const struct px3_reloc ' + name + '_relocs[] = {' +
                      ','.join('{%d,%d}' % r for r in relocs) + '};\n')
    header.append('static const struct px3_component components[] = {\n')
    for name, _ in names:
        header.append('{"' + name + '", ' + name + '_code, sizeof(' + name +
                      '_code), ' + name + '_relocs, ARRAY_SIZE(' + name + '_relocs)},\n')
    header.append('};\n')
    overlay(source / 'kernel/component-bytes.h', ''.join(header))
    driver = source / 'kernel/px3_boot_probe.c'
    if driver.is_symlink():
        driver.unlink()
    driver.symlink_to(HERE / 'probe.c')
    overlay(source / 'kernel/Makefile', (ROOT / 'kernel/kernel/Makefile').read_text() +
            '\nobj-y += px3_boot_probe.o\n')
    original = (ROOT / 'kernel/init/main.c').read_text()
    needle = '\tsmp_prepare_cpus(setup_max_cpus);\n'
    if original.count(needle) != 1:
        raise RuntimeError('boot hook location changed')
    modified = original.replace(needle, needle + '\tpx3_boot_probe("pre_workqueues");\n')
    modified = modified.replace('static noinline void __init kernel_init_freeable(void);',
        'void __init px3_boot_probe(const char *stage);\n'
        'static noinline void __init kernel_init_freeable(void);')
    overlay(source / 'init/main.c', modified)
    original = (ROOT / 'kernel/kernel/bpf/helpers.c').read_text()
    start = 'static int __init kfunc_init(void)\n'
    modified = original.replace(start, 'void __init px3_boot_probe(const char *stage);\n\n' + start)
    first = '\tret = register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING, &generic_kfunc_set);'
    last = '\treturn ret ?: register_btf_kfunc_id_set(BPF_PROG_TYPE_UNSPEC, &common_kfunc_set);'
    if original.count(start) != 1 or original.count(first) != 1 or original.count(last) != 1:
        raise RuntimeError('stock call-registration location changed')
    modified = modified.replace(first, '\tpx3_boot_probe("pre_registration");\n' + first)
    modified = modified.replace(last,
        '\tret = ret ?: register_btf_kfunc_id_set(BPF_PROG_TYPE_UNSPEC, &common_kfunc_set);\n'
        '\tpr_info("PX3_BTF_REGISTER error=%d\\n", ret);\n'
        '\tpx3_boot_probe("post_registration");\n\treturn ret;')
    overlay(source / 'kernel/bpf/helpers.c', modified)
    # Observe diagnostic text without a userspace log buffer at early boot.
    # This prints the existing formatter's text; its return value, verifier
    # analyses, admission rules and instruction stream are unchanged.
    original = (ROOT / 'kernel/kernel/bpf/log.c').read_text()
    needle = '\tn = vscnprintf(log->kbuf, BPF_VERIFIER_TMP_LOG_SIZE, fmt, args);\n'
    if original.count(needle) != 1:
        raise RuntimeError('verifier diagnostic formatter location changed')
    modified = original.replace(needle, needle +
        '\tif (log->level == BPF_LOG_LEVEL1 && !log->ubuf)\n'
        '\t\tpr_info("PX3_BTF_VERIFIER: %s%s", log->kbuf,\n'
        '\t\t\tn > 0 && log->kbuf[n - 1] == \'\\n\' ? "" : "\\n");\n')
    overlay(source / 'kernel/bpf/log.c', modified)
    patch = []
    for name in ('init/main.c', 'kernel/Makefile', 'kernel/bpf/helpers.c', 'kernel/bpf/log.c'):
        patch.extend(difflib.unified_diff(
            (ROOT / 'kernel' / name).read_text().splitlines(keepends=True),
            (source / name).read_text().splitlines(keepends=True),
            fromfile='a/' + name, tofile='b/' + name))
    (out / 'native-overlay.patch.gz').write_bytes(gzip.compress(''.join(patch).encode()))
    (out / 'component-bytes.h.gz').write_bytes(
        gzip.compress((source / 'kernel/component-bytes.h').read_bytes()))
    if not args.reuse_build:
        shutil.copy2(args.config, build / '.config')
        run([ROOT / 'kernel/scripts/config', '--file', build / '.config',
             '-d', 'EBPFOS', '-e', 'DEBUG_INFO_BTF',
             '--set-str', 'LOCALVERSION', '-px3-boot-btf'])
    make = ['make', '-s', '-C', source, 'O=' + str(build), 'LLVM=-18', '-j2']
    run([*make, 'olddefconfig'])
    (out / 'config.gz').write_bytes(gzip.compress((build / '.config').read_bytes()))
    run(['git', '-C', ROOT / 'kernel', 'rev-parse', 'HEAD'])
    run(['git', '-C', ROOT / 'kernel', 'diff'])
    run([*make, 'bzImage'])
    text = guest.linux_guest(out, build / 'arch/x86/boot/bzImage', {},
                            '/bin/busybox true', cpus=4, append='loglevel=7')
    summary_txt = out / 'linux-summary.txt'
    if summary_txt.exists():
        summary_txt.with_suffix('.txt.gz').write_bytes(gzip.compress(summary_txt.read_bytes()))
        summary_txt.unlink()
    stages, records = [], []
    for line in text.splitlines():
        fields = dict(re.findall(r'(\w+)=([\w-]+)', line))
        if 'PX3_BTF_STAGE ' in line:
            stages.append(fields)
        if 'PX3_BTF_RESULT ' in line:
            records.append(fields)
    report = {'stages': stages, 'results': records}
    (out / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
    expected = ['pre_workqueues', 'early', 'pure', 'core',
                'pre_registration', 'post_registration', 'late']
    if [s['stage'] for s in stages] != expected or len(records) != 28:
        raise RuntimeError('incomplete boot observations')
    for s in stages:
        if s['btf_error'] != '0' or int(s['lock_id']) == 0 or int(s['unlock_id']) == 0:
            raise RuntimeError('BTF parsing or link-time resolution failed: ' + str(s))
    for r in records:
        admitted = r['component'] == 'constant' or (
            r['component'] == 'pair' and r['stage'] in ('post_registration', 'late'))
        if (admitted and (r['error'] != '0' or r['value'] != '74565' or r['jited'] != '1') or
                not admitted and int(r['error']) >= 0 or
                r['preempt_delta'] != '0' or r['irq_changed'] != '0'):
            raise RuntimeError('admission, execution or context mismatch: ' + str(r))
    if 'PX3_BTF_REGISTER error=0' not in text:
        raise RuntimeError('stock registration failed')
    if 'unmatched rcu read unlock (kernel function bpf_rcu_read_unlock)' not in text:
        raise RuntimeError('unowned unlock did not reach RCU checking')
    if 'BPF_EXIT instruction in main prog cannot be used inside bpf_rcu_read_lock-ed region' not in text:
        raise RuntimeError('unbalanced scope did not reach RCU checking')
    print('PX3_BOOT_BTF passed=28 stages=7 scratch=' + str(work))


if __name__ == '__main__':
    main()
