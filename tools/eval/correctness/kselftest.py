"""Kernel selftests of the system-call interface on Native and on the compiled image.

Builds the selftests of TARGETS statically out of tree (headers installed into
/var/tmp, nothing written under kernel/), boots the tree's Native image and its
compiled (aot) image, runs every test binary in each guest under a timeout, and
compares per binary the exit code and the TAP verdict lines (ok / not ok / skip,
without numbers). Every difference is a row in differences.csv; results.csv lists
every binary with both verdicts.

usage (queue: python3 -m tools.jobs submit --kvm --task CORE -- ...):
  python3 tools/eval/correctness/kselftest.py --tree T --out DIR [--timeout 40]
"""
import argparse
import csv
import json
from datetime import datetime, timezone
import time
import re
import subprocess
import sys
import tarfile
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.common import file_lock  # noqa: E402
import fcntl  # noqa: E402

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


def launch(names, timeout, sampled=False):
    lines = ['exec 2>/output/controller.stderr', '/bin/busybox ln -s busybox /bin/sh',
             '/bin/busybox mkdir -p /tmp /dev/shm', '/bin/busybox mount -t tmpfs none /tmp',
             '/bin/busybox mount -t tmpfs none /dev/shm', 'cd /tmp']
    if sampled:
        lines.append('echo CASE_CORRECTNESS_START > /dev/console')
    for name in names:
        lines.append('/bin/busybox timeout %d /kst/%s > /output/%s.out 2>&1; echo $? > /output/%s.rc'
                     % (timeout, name, name, name))
    if sampled:
        lines.append('echo CASE_CORRECTNESS_END > /dev/console')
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


def retained_archive(archive, destination=None, names=None):
    patterns=([prefix+name for name in names for prefix in ('./','')] if names else ['./kst/*','kst/*'])
    options = ['-idm', '--no-absolute-filenames', *patterns] if destination else ['-it']
    with subprocess.Popen(['gzip', '-dc', str(archive)], stdout=subprocess.PIPE) as source:
        with subprocess.Popen(['cpio', *options, '--quiet'], cwd=destination,
                              stdin=source.stdout, stdout=subprocess.PIPE, text=True) as consumer:
            listing, _ = consumer.communicate()
        # cpio stops at TRAILER!!! before gzip's padding ends. Keep the reader
        # open and drain that tail so a valid retained archive does not SIGPIPE.
        while source.stdout.read(1024 * 1024):
            pass
        source.stdout.close()
        if source.wait():
            raise subprocess.CalledProcessError(source.returncode, source.args)
        if consumer.returncode:
            raise subprocess.CalledProcessError(consumer.returncode, consumer.args)
    return [line.strip().removeprefix('./') for line in listing.splitlines()
            if line.strip().removeprefix('./').startswith('kst/')]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--timeout', type=int, default=40)
    parser.add_argument('--sample', action='store_true', help='separate time-sampled execution lower-bound observation')
    parser.add_argument('--sample-interval', type=float, default=0.1)
    parser.add_argument('--cases', type=Path, help='reuse retained kst/<name> binaries without building')
    parser.add_argument('--cases-archive', type=Path, help='reuse kst/ binaries in a retained gzip cpio guest archive')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--package',type=Path,
                        help='package (files.json) built for the aot image, published globally before the aot arm runs')
    parser.add_argument('--arms', default='native,aot',
                        help='arms to boot; a run of one arm reports its return codes and '
                             'writes no differences, because agreement needs both')
    args = parser.parse_args()
    if args.dry_run:
        names = []
        if args.cases_archive:
            names = retained_archive(args.cases_archive)
        print(json.dumps(dict(cases=str(args.cases), cases_archive=str(args.cases_archive),
                              archived_case_paths=names, arms=args.arms, out=str(args.out),
                              sampled=args.sample, sample_interval=args.sample_interval,
                              build=False if args.cases or args.cases_archive else 'source mode not executed')))
        return
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.cases_archive:
        retained = out/'retained-cases'
        retained.mkdir(parents=True, exist_ok=True)
        retained_archive(args.cases_archive, retained)
        args.cases = retained
    if args.cases:
        binaries = sorted(p for p in (args.cases/'kst').iterdir() if p.is_file())
        names = [p.name for p in binaries]
    else:
        binaries = build()
        names = [label(path) for path in binaries]
    files = {'kst/'+name: path for name, path in zip(names, binaries)}
    from tools.eval.workloads.applications import observed_launch, measurement_files
    files.update(measurement_files(tree,out))
    script = observed_launch(launch(names, args.timeout, args.sample))
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    arms = [a.strip() for a in args.arms.split(',') if a.strip()]
    unknown = set(arms) - {'native', 'aot'}
    if unknown:
        raise SystemExit('unknown arm(s): %s' % ', '.join(sorted(unknown)))
    collected, incomplete = {}, {}
    # The identity is read and both guests launched under the tree's SHARED
    # lock, so a rebuild cannot replace an image between the stat and the
    # second boot (KOPS, 2026-11-14).
    with file_lock(tree/'.lock', fcntl.LOCK_SH):
        identity = {}
        for arm in arms:
            image = tree / 'inputs' / (arm + '.bzImage')
            stat = image.stat() if image.is_file() else None
            identity[arm] = dict(size=stat.st_size if stat else None,
                                  mtime=datetime.fromtimestamp(stat.st_mtime, timezone.utc)
                                  .isoformat(timespec='seconds') if stat else None)
        (out/'images.json').write_text(json.dumps(identity, indent=1) + '\n')
        for arm in arms:
            work = out/('work-'+arm)
            work.mkdir(exist_ok=True)
            # An arm that panics before userspace raises 'guest incomplete'; without
            # this the whole run aborts and the arm that DID finish writes nothing.
            try:
                launcher, sampling = guest, {}
                if args.sample:
                    from tools.kvm_guest.rip_sampler import sampled_guest
                    launcher, sampling = sampled_guest, dict(tree=tree, arm=arm, interval=args.sample_interval)
                from tools.eval.workloads.applications import PACKAGE_LAUNCH, package_files
                arm_files, arm_script = ((dict(files, **package_files(args.package.resolve(), work, script)), PACKAGE_LAUNCH)
                                         if args.package and arm == 'aot' else (files, script))
                launcher(work, out/arm, tree/'inputs'/(arm+'.bzImage'), arm_files, arm_script, 'run', memory_mib=2048,
                      timeout_seconds=max(1200, len(names)*args.timeout), retire_staging=True, **sampling)
            except RuntimeError as error:
                if 'guest incomplete' not in str(error):
                    raise
                # guest() raises before writing run-output.tar.gz, and a reused
                # output directory can hold a stale one; read neither.
                incomplete[arm] = str(error)
                collected[arm] = {name: ('', []) for name in names}
                continue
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
    rows, differences, unpaired = [], [], []
    for name in names:
        # A test an arm never reached has no return code, and a guest that died
        # leaves an empty one; comparing two missing results makes an
        # incomplete pair agree (the same defect KOPS found in the LTP runner,
        # 2026-11-14).
        native = collected.get('native', {}).get(name, ('', []))
        aot = collected.get('aot', {}).get(name, ('', []))
        # 'absent' is the CSV's word for a missing code, not a code: if a
        # fallback ever supplies it, it must not count as produced.
        compared = bool(native[0] and aot[0]) and 'absent' not in (native[0], aot[0])
        agrees = compared and native == aot
        row = dict(test=name, native_rc=native[0] or 'absent', aot_rc=aot[0] or 'absent',
                   native_lines=len(native[1]), aot_lines=len(aot[1]),
                   compared=compared, same=agrees)
        rows.append(row)
        if not compared:
            missing = [arm for arm, got in (('native', native), ('aot', aot)) if not got[0]]
            unpaired.append(dict(row, missing='+'.join(missing)))
        elif not agrees:
            differences.append(dict(row, only_native=' | '.join(sorted(set(native[1])-set(aot[1])))[:400],
                                    only_aot=' | '.join(sorted(set(aot[1])-set(native[1])))[:400]))
    for name, table in (('results.csv', rows), ('differences.csv', differences),
                        ('unpaired.csv', unpaired)):
        if not table and name != 'results.csv':
            continue
        with (out/name).open('w', newline='') as stream:
            extra = {'differences.csv': ['only_native', 'only_aot'], 'unpaired.csv': []}
            fields = list(rows[0]) + extra.get(name, [])
            if table and 'missing' in table[0]:
                fields = fields + ['missing']
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(table)
    if incomplete:
        (out/'incomplete.json').write_text(json.dumps(incomplete, indent=1) + '\n')
    both = {'native', 'aot'} <= set(collected)
    if not both:
        status = 0
        for arm in arms:
            got = collected.get(arm, {})
            counts = {}
            for name in names:
                rc = got.get(name, ('', []))[0] or 'absent'
                counts[rc] = counts.get(rc, 0) + 1
            print('%s rc counts %s' % (arm, ' '.join('%s:%d' % kv for kv in sorted(counts.items()))))
            if any(not got.get(name, ('', []))[0] for name in names):
                status = 1
        return status
    print(len(rows), 'tests,', sum(r['compared'] for r in rows), 'compared,',
          len(differences), 'differ,', len(unpaired), 'unpaired')
    return 0 if not (incomplete or unpaired or differences) else 1


if __name__ == '__main__':
    main()
