"""Kernel selftests of the system-call interface on Native and on the compiled image.

Builds the selftests of TARGETS statically out of tree (headers installed into
/var/tmp, nothing written under kernel/), boots the tree's Native image and its
compiled (aot) image, runs every test binary in each guest under a timeout, and
compares per binary the exit code and the TAP verdict lines (ok / not ok / skip,
without numbers). Every difference is a row in differences.csv; results.csv lists
every binary with both verdicts.

usage (queue: python3 -m tools.jobs submit --kvm --lane CORE -- ...):
  python3 experiments/correctness/kselftest/run.py --tree T --out DIR [--timeout 40]
"""
import argparse
import csv
import re
import subprocess
import sys
import tarfile
import io
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402

TARGETS = ('clone3 futex kcmp mincore membarrier pidfd filelock ipc rlimits signal ptrace x86 '
           'core mount mseal_system_mappings landlock syscall_user_dispatch rseq sync').split()
SCRATCH = Path('/var/tmp/core-kst')
HEADERS = Path('/var/tmp/core-khdr')


def build():
    kernel = ROOT/'kernel'
    subprocess.run(['make', '-s', '-C', str(kernel), 'ARCH=x86', 'O='+str(HEADERS), 'headers_install',
                    'INSTALL_HDR_PATH='+str(HEADERS/'usr'), '-j8'], check=True)
    for target in TARGETS:
        subprocess.run(['make', '-s', '-C', str(kernel/'tools/testing/selftests'), 'TARGETS='+target,
                        'O='+str(SCRATCH), 'KHDR_INCLUDES=-I'+str(HEADERS/'usr/include'),
                        'EXTRA_CFLAGS=-static', 'LDFLAGS=-static', '-j16'], capture_output=True)
    return sorted(path for path in SCRATCH.rglob('*') if path.is_file() and path.stat().st_mode & 0o111
                  and path.suffix not in ('.sh', '.py') and 'kselftest/' in str(path)
                  and subprocess.run(['file', str(path)], capture_output=True, text=True).stdout.count('statically linked'))


def label(path):
    return str(path.relative_to(SCRATCH/'kselftest')).replace('/', '__')


def launch(names, timeout):
    lines = ['exec 2>/output/controller.stderr', '/bin/busybox ln -s busybox /bin/sh',
             '/bin/busybox mkdir -p /tmp /dev/shm', '/bin/busybox mount -t tmpfs none /tmp',
             '/bin/busybox mount -t tmpfs none /dev/shm', 'cd /tmp']
    for name in names:
        lines.append('/bin/busybox timeout %d /kst/%s > /output/%s.out 2>&1; echo $? > /output/%s.rc'
                     % (timeout, name, name, name))
    lines.append('/bin/busybox dmesg > /output/dmesg')
    return '\n'.join(lines)+'\n'


def verdicts(text):
    result = []
    for line in text.splitlines():
        match = re.match(r'\s*(ok|not ok)\s+\d+\s*(.*)', line)
        if match:
            name = re.sub(r'\s*#.*', lambda m: m.group(0) if re.search(r'SKIP|TODO|XFAIL', m.group(0)) else '', match.group(2))
            result.append(match.group(1)+' '+re.sub(r'\d+', 'N', name).strip())
        elif re.match(r'\s*#\s*(Totals|Pass|Fail).*', line):
            result.append(re.sub(r'\d+', 'N', line.strip()))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--timeout', type=int, default=40)
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    binaries = build()
    names = [label(path) for path in binaries]
    files = {'kst/'+name: path for name, path in zip(names, binaries)}
    script = launch(names, args.timeout)
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    collected = {}
    for arm in ('native', 'aot'):
        work = out/('work-'+arm)
        work.mkdir(exist_ok=True)
        guest(work, out/arm, tree/'inputs'/(arm+'.bzImage'), files, script, 'run', memory_mib=2048,
              timeout_seconds=max(1200, len(names)*args.timeout), retire_staging=True)
        archive = tarfile.open(out/arm/'run-output.tar.gz')
        arm_results = {}
        for name in names:
            def member(suffix):
                try:
                    return archive.extractfile('./%s.%s' % (name, suffix)).read().decode(errors='replace')
                except KeyError:
                    return ''
            arm_results[name] = (member('rc').strip(), verdicts(member('out')))
        collected[arm] = arm_results
    rows, differences = [], []
    for name in names:
        native, aot = collected['native'][name], collected['aot'][name]
        row = dict(test=name, native_rc=native[0], aot_rc=aot[0], native_lines=len(native[1]),
                   aot_lines=len(aot[1]), same=native == aot)
        rows.append(row)
        if native != aot:
            differences.append(dict(row, only_native=' | '.join(sorted(set(native[1])-set(aot[1])))[:400],
                                    only_aot=' | '.join(sorted(set(aot[1])-set(native[1])))[:400]))
    for name, table in (('results.csv', rows), ('differences.csv', differences)):
        with (out/name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]) + (['only_native', 'only_aot'] if name == 'differences.csv' else []))
            writer.writeheader()
            writer.writerows(table)
    print(len(rows), 'tests,', len(differences), 'differ')


if __name__ == '__main__':
    main()
