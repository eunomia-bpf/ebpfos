"""LTP syscall cases on Native and on the compiled image, compared case by case.

LTP is not installed in this container, so the cases are built from an LTP
checkout (``--ltp DIR``) as static binaries in /var/tmp and run in both guests.
A case's verdict is its exit code and its own PASS/FAIL/CONF/TBROK/TFAIL lines
with the counters and ids removed, so two kernels that both fail a case for the
same reason compare equal.

Nothing is written under kernel/. The build tree is /var/tmp (regenerable).

usage (queue): python3 tools/eval/correctness/ltp.py --tree T --out DIR --ltp DIR [--timeout 60]
"""
import argparse
import csv
import gzip
import json
from datetime import datetime, timezone
import time
import re
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.common import file_lock  # noqa: E402
import fcntl  # noqa: E402

SCRATCH = Path('/var/tmp/core-ltp')

# Ordinary syscall paths that need no device, no filesystem image and one user.
CASES = ('access chdir chmod chown chroot close creat dup dup3 fcntl fstat fstatfs ftruncate '
         'getcwd getdents getpid getppid getuid getgid link lseek mkdir mknod open pipe '
         'read readlink readv rename rmdir sendfile setgid setuid sigaction stat statfs '
         'symlink truncate umask uname unlink utime utimes write writev').split()

# LTP prints "<file>.c:<line>: TBROK: ..." — the verdict follows a source
# location, so anchoring at the start of the line matches nothing and every
# case compared as an empty verdict list (measured 2026-11-13: all 214 rows
# of raw/ltp-20261112 had 0 lines on both arms).
VERDICT = re.compile(r'(?:^|\s)(PASS|FAIL|CONF|TBROK|TFAIL|TWARN|TPASS)\b\s*:?\s*(.*)$')


def libltp(ltp):
    """libltp.a, built with gcc from the checkout's own library sources.

    LTP's Makefile needs a configured in-tree build and a generator step this
    container lacks; compiling lib/*.c directly with the same -DLTPLIB the
    Makefile passes produces the same static library, and every case then links
    against it with one gcc command.
    """
    target = SCRATCH / 'libltp.a'
    objects = []
    for source in sorted((ltp / 'lib').glob('*.c')):
        obj = SCRATCH / 'obj' / (source.stem + '.o')
        obj.parent.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(['gcc', '-c', '-DLTPLIB', '-static', '-O1',
                                 '-I' + str(ltp / 'lib'), '-I' + str(ltp / 'include'),
                                 '-I' + str(ltp / 'include' / 'old'), str(source), '-o', str(obj)],
                                capture_output=True, text=True)
        if result.returncode == 0:
            objects.append(str(obj))
    if not objects:
        raise SystemExit('libltp built no objects from ' + str(ltp / 'lib'))
    subprocess.run(['ar', 'rcs', str(target), *objects], check=True)
    return target


def build(ltp, library):
    """Static binaries of CASES, one gcc command each against the library."""
    binaries = []
    for group in CASES:
        source = ltp / 'testcases' / 'kernel' / 'syscalls' / group
        if not source.is_dir():
            continue
        # A directory holds one or more cases; each top-level .c is one case.
        for entry in sorted(source.glob('*.c')):
            target = SCRATCH / group / entry.stem
            target.parent.mkdir(parents=True, exist_ok=True)
            result = subprocess.run(['gcc', '-DLTPLIB', '-static', '-O1',
                                     '-I' + str(ltp / 'include'), '-I' + str(ltp / 'include' / 'old'),
                                     str(entry), str(library), '-o', str(target)],
                                    capture_output=True, text=True)
            if result.returncode == 0:
                binaries.append(target)
    return binaries


def launch(names, timeout, sampled=False):
    # creat07 and creat07_child TBROK with "LTP_IPC_PATH is not defined"; the
    # variable is how the library tells a child process where the parent's
    # shared segment is, so it is exported for the whole run.
    lines = ['exec 2>/output/controller.stderr', '/bin/busybox ln -s busybox /bin/sh',
             '/bin/busybox mkdir -p /tmp /dev/shm', '/bin/busybox mount -t tmpfs none /tmp',
             '/bin/busybox mount -t tmpfs none /dev/shm',
             '/bin/busybox rm -f /tmp/ltp_ipc',
             'export LTP_IPC_PATH=/tmp/ltp_ipc', 'cd /tmp']
    if sampled:
        lines.append('echo CASE_CORRECTNESS_START > /dev/console')
    for name in names:
        lines.append('/bin/busybox timeout %d /ltp/%s > /output/%s.out 2>&1; echo $? > /output/%s.rc'
                     % (timeout, name, name, name))
    if sampled:
        lines.append('echo CASE_CORRECTNESS_END > /dev/console')
    lines.append('/bin/busybox dmesg > /output/dmesg')
    return '\n'.join(lines) + '\n'


def verdicts(text):
    """The case's own verdict lines, with counters and ids removed."""
    result = []
    for line in text.splitlines():
        match = VERDICT.search(line)
        if match:
            # A verdict's meaning is its text, not the identifiers in it: LTP
            # names a random /tmp/LTP_xxxx directory per run and prints
            # addresses, so masking only decimal digits made four cases differ
            # for reasons that are the same in both arms (measured 2026-11-13:
            # chroot02 differed by its tmpdir name, getdents02 by a pointer).
            tail = re.sub(r'/tmp/LTP_[A-Za-z0-9]+', '/tmp/LTP_X', match[2])
            tail = re.sub(r'0x[0-9a-fA-F]+', '0xX', tail)
            # Digits attached to an identifier are the case's own per-run
            # names: fcntl02 names its descriptor fcntl02_249 on one kernel
            # and fcntl02_250 on the other, and file_273 against file_274
            # (measured 2026-11-13, five cases). The meaning is the call and
            # its arguments, not the counter.
            tail = re.sub(r'(?<=[A-Za-z_.])\d+', 'N', tail)
            tail = re.sub(r'\b\d+\b', 'N', tail).strip()
            result.append(match[1] + ' ' + tail[:200])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--ltp', type=Path, help='an LTP checkout with testcases/kernel/syscalls')
    parser.add_argument('--cases', type=Path,
                        help='a directory of already-built static cases (ltp/<name>); used when '
                             'no checkout is available in the container, so the same binaries '
                             'that produced an earlier result are the ones re-run')
    parser.add_argument('--timeout', type=int, default=60)
    parser.add_argument('--sample', action='store_true', help='separate time-sampled execution lower-bound observation')
    parser.add_argument('--sample-interval', type=float, default=0.1)
    parser.add_argument('--arms', default='native,aot',
                        help='arms to boot; a run of one arm reports its return codes and '
                             'writes no differences, because agreement needs both')
    parser.add_argument('--package',type=Path,
                        help='package (files.json) built for the aot image, published globally before the aot arm runs')
    parser.add_argument('--dry-run', action='store_true', help='list retained test inputs; no build or guest')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(cases=str(args.cases), arms=args.arms,
            binaries=[str(p) for p in sorted((args.cases/'ltp').iterdir()) if p.is_file()] if args.cases else [],
            build=False if args.cases else 'source mode not executed', out=str(args.out),
            sampled=args.sample, sample_interval=args.sample_interval)))
        return
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.cases:
        binaries = sorted(path for path in (args.cases / 'ltp').iterdir() if path.is_file())
    elif not args.ltp or not (args.ltp / 'testcases' / 'kernel' / 'syscalls').is_dir():
        raise SystemExit('LTP source not available: pass --ltp DIR (a checkout with '
                         'testcases/kernel/syscalls) or --cases DIR of built cases')
    else:
        binaries = build(args.ltp, libltp(args.ltp))
    if not binaries:
        raise SystemExit('LTP build produced no binaries under ' + str(SCRATCH))
    names = [path.name for path in binaries]
    # 42 cases call getpwnam("nobody") and fail on a guest with no user
    # database at all. kvm_guest copies each entry here into the guest root, so
    # the file goes in beside the binaries rather than into a separate image.
    # chmod07 additionally wants getgrnam("daemon"), so the group database goes
    # in beside the user one; the entries match what a minimal base carries.
    passwd = out/'passwd'
    passwd.write_text('root:x:0:0:root:/:/bin/sh\n'
                      'nobody:x:65534:65534:nobody:/:/bin/sh\n')
    group = out/'group'
    group.write_text('root:x:0:\n'
                     'daemon:x:1:\n'
                     'nobody:x:65534:\n')
    # ftruncate04 TBROKs with "Cannot parse kernel .config": tst_kconfig reads
    # /proc/config.gz and then /boot/config-<release>, and the guest has
    # neither. The tree's own config is the running kernel's config, so it is
    # supplied under the release the tree records, plus /proc/config.gz.
    files = {'etc/passwd': passwd, 'etc/group': group}
    config = tree/'build'/'.config'
    release = tree/'build'/'include'/'config'/'kernel.release'
    if config.is_file() and release.is_file():
        name = 'boot/config-' + release.read_text().strip()
        files[name] = config
        gzipped = out/'config.gz'
        gzipped.write_bytes(gzip.compress(config.read_bytes()))
        files['proc/config.gz'] = gzipped
    files.update({'ltp/' + name: path for name, path in zip(names, binaries)})
    from tools.eval.workloads.applications import observed_launch, measurement_files
    files.update(measurement_files(tree,out))
    script = observed_launch(launch(names, args.timeout, args.sample))
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    arms = [a.strip() for a in args.arms.split(',') if a.strip()]
    unknown = set(arms) - {'native', 'aot'}
    if unknown:
        raise SystemExit('unknown arm(s): %s' % ', '.join(sorted(unknown)))
    collected, incomplete = {}, {}
    # The identity is read and both guests are launched under the tree's
    # SHARED lock, so an exclusive rebuild cannot replace an image between the
    # stat and the second boot (KOPS, 2026-11-14). A shared holder still
    # blocks an exclusive writer; two readers run together. It is the list this
    # run was given, so the lock is held only for the arms being compared.
    with file_lock(tree/'.lock', fcntl.LOCK_SH):
        # Which images produced this result: size and modification time, the
        # same identity the rest of the pipeline uses (no digest of our own).
        # Read INSIDE the lock, so the identity is the one the guests below
        # actually boot.
        identity = {}
        for arm in arms:
            image = tree / 'inputs' / (arm + '.bzImage')
            stat = image.stat() if image.is_file() else None
            identity[arm] = dict(size=stat.st_size if stat else None,
                                  mtime=datetime.fromtimestamp(stat.st_mtime, timezone.utc)
                                  .isoformat(timespec='seconds') if stat else None)
        (out/'images.json').write_text(json.dumps(identity, indent=1) + '\n')
        for arm in arms:
            work = out / ('work-' + arm)
            work.mkdir(exist_ok=True)
            # An arm that panics before userspace raises 'guest incomplete' from
            # guest(), and it used to abort the whole run so the arm that HAD
            # finished wrote no results at all (job 798: Native completed, the aot
            # arm panicked on the 15:13 artifact, and no results.csv appeared).
            # Record the incomplete arm and let the other one be reported.
            try:
                launcher, sampling = guest, {}
                if args.sample:
                    from tools.kvm_guest.rip_sampler import sampled_guest
                    launcher, sampling = sampled_guest, dict(tree=tree, arm=arm, interval=args.sample_interval)
                from tools.eval.workloads.applications import PACKAGE_LAUNCH, package_files
                arm_files, arm_script = ((dict(files, **package_files(args.package.resolve(), work, script)), PACKAGE_LAUNCH)
                                         if args.package and arm == 'aot' else (files, script))
                launcher(work, out / arm, tree / 'inputs' / (arm + '.bzImage'), arm_files, arm_script, 'run',
                      memory_mib=2048, timeout_seconds=max(1800, len(names) * args.timeout),
                      retire_staging=True, **sampling)
            except RuntimeError as error:
                if 'guest incomplete' not in str(error):
                    raise
                # guest() raises this BEFORE writing run-output.tar.gz, so an arm
                # that died has no archive of its own - and a reused output
                # directory may still hold an earlier run's. Read none of it: the
                # arm is recorded as having produced nothing.
                incomplete[arm] = str(error)
                collected[arm] = {name: ('', []) for name in names}
                continue
            archive = tarfile.open(out / arm / 'run-output.tar.gz')
            arm_results = {}
            for name in names:
                def member(suffix):
                    try:
                        return archive.extractfile('./%s.%s' % (name, suffix)).read().decode(errors='replace')
                    except KeyError:
                        return ''
                arm_results[name] = (member('rc').strip(), verdicts(member('out')))
            collected[arm] = arm_results
    # Agreement needs both arms. With one arm there is nothing to compare, so
    # 'same' is left empty rather than being computed against a missing arm -
    # which would call every case different and exit 1 on a healthy run.
    both = {'native', 'aot'} <= set(collected)
    rows, differences, unpaired = [], [], []
    for name in names:
        # A case an arm never reached has no return code at all; a guest that
        # died leaves an EMPTY one. Both are missing, and neither may be
        # compared: with empty rc on both sides an incomplete pair would agree
        # trivially and pass the whole run (KOPS, 2026-11-14).
        native = collected.get('native', {}).get(name, ('', []))
        aot = collected.get('aot', {}).get(name, ('', []))
        native_rc = native[0] or 'absent'
        aot_rc = aot[0] or 'absent'
        # A case's verdicts are a set, not a sequence: mkdir09 runs its steps
        # from several threads, so the same six TPASS lines arrive in a
        # different order on each kernel (measured 2026-11-13). The exit code
        # is compared exactly and the verdict lines as a multiset.
        # 'absent' is the CSV's word for a missing code, not a code: if a
        # fallback ever supplies it, it must not count as produced.
        compared = bool(native[0] and aot[0]) and 'absent' not in (native[0], aot[0])
        agrees = compared and (native[0], sorted(native[1])) == (aot[0], sorted(aot[1]))
        row = dict(case=name, native_rc=native_rc, aot_rc=aot_rc,
                   native_lines=len(native[1]), aot_lines=len(aot[1]),
                   compared=compared, same=agrees)
        rows.append(row)
        if not compared:
            missing = []
            if not native[0]:
                missing.append('native')
            if not aot[0]:
                missing.append('aot')
            unpaired.append(dict(row, missing='+'.join(missing)))
        elif not agrees:
            differences.append(dict(row,
                                    only_native=' | '.join(sorted(set(native[1]) - set(aot[1])))[:400],
                                    only_aot=' | '.join(sorted(set(aot[1]) - set(native[1])))[:400]))
    if incomplete:
        (out / 'incomplete.json').write_text(json.dumps(incomplete, indent=1) + '\n')
    with (out / 'results.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (out / 'differences.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['case', 'native_rc', 'aot_rc', 'native_lines',
                                                    'aot_lines', 'compared', 'same',
                                                    'only_native', 'only_aot'])
        writer.writeheader()
        writer.writerows(differences)
    if unpaired:
        with (out / 'unpaired.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(unpaired[0]))
            writer.writeheader()
            writer.writerows(unpaired)
    if both:
        print('cases %d compared %d identical %d differing %d unpaired %d'
              % (len(rows), sum(r['compared'] for r in rows), sum(r['same'] for r in rows),
                 len(differences), len(unpaired)))
        # An incomplete arm is a failed run even when every compared row
        # agrees, and so is a case one arm reached and the other did not.
        return 0 if not (incomplete or unpaired or differences) else 1
    # One arm: report what it produced, and count the cases it reached at all.
    status = 0
    for arm in arms:
        got = collected.get(arm, {})
        counts = {}
        for name in names:
            rc = got.get(name, ('', []))[0] or 'absent'
            counts[rc] = counts.get(rc, 0) + 1
        print('%s rc counts %s' % (arm, ' '.join('%s:%d' % kv for kv in sorted(counts.items()))))
        # A requested arm succeeds only if every case produced a return code;
        # a populated dict of empty rcs is truthy but measured nothing.
        if any(not got.get(name, ('', []))[0] for name in names):
            status = 1
    return status


if __name__ == '__main__':
    raise SystemExit(main())
