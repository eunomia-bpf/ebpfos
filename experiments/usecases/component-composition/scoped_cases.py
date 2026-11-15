"""Case correctness inside the composed scope: the same binary, two scopes.

The composition run (scoped.py) shows that a published variant serves its own
cgroup and that the rest of the kernel stays shared. This asks the next
question the claim needs: is the composed scope *correct*? Every case runs
twice in one boot, each time in one of the two cgroups, while the variant is
live in one of them:

- in `left`, which holds the agent-written variant of the shared component, so
  the case's syscalls run through the changed bodies;
- in `right`, which keeps the image's own bodies, so the case's syscalls run
  through the shared kernel unchanged.

A case passes in scope when its own verdict lines and exit code are identical
in the two cgroups. A case whose *observed* result differs between scopes is a
composition defect even though both scopes may be individually plausible: the
same interface answered differently depending on who calls it.

The no-publication pass runs the same pairs before any variant is published,
so a difference the boot would show anyway is not attributed to a variant.

The case binaries are the ones experiments/correctness/ltp/run.py built
(`--cases DIR` holding `ltp/<name>`), so nothing is rebuilt here.

usage: scoped_cases.py --tree T --pair DIR/pair.json --run NAME --cases DIR
"""
import argparse
import fcntl
import json
import re
from datetime import datetime, timezone
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.common import file_lock  # noqa: E402
from tools.toolchain import path as tool_path  # noqa: E402

VERDICT = re.compile(r'(?:^|\s)(PASS|FAIL|CONF|TBROK|TFAIL|TWARN|TPASS)\b\s*:?\s*(.*)$')
TAP = re.compile(r'^\s*(ok|not ok)\s+\d+\s*(.*)$')
TAP_PLAN_SKIP = re.compile(r'^\s*1\.\.0\s*#\s*SKIP\b\s*(.*)$')


def verdicts(text, tap=False):
    """A case's own verdict lines, with identifiers and counters masked.

    Two corpora share this runner: LTP, whose verdict follows a source
    location, and the kernel selftests, whose verdict is TAP. Both mask the
    same things, because a difference must be a behaviour difference: a
    random tmpdir, a pointer, and the case's own per-run counter.
    """
    result = []
    for line in text.splitlines():
        if tap and (match := TAP_PLAN_SKIP.match(line)):
            # '1..0 # SKIP <reason>' is a whole-file skip: the binary ran
            # nothing and said why. It has no ok/not ok line, so without this
            # it would be classified `silent`, which is a different fact
            # (one ipc__msgque run in job 728 is exactly this, 2026-11-13).
            result.append('SKIP ' + match[1].strip()[:200])
            continue
        match = TAP.match(line) if tap else VERDICT.search(line)
        if match:
            tail = re.sub(r'/tmp/LTP_[A-Za-z0-9]+', '/tmp/LTP_X', match[2])
            tail = re.sub(r'0x[0-9a-fA-F]+', '0xX', tail)
            tail = re.sub(r'(?<=[A-Za-z_.])\d+', 'N', tail)
            tail = re.sub(r'\b\d+\b', 'N', tail).strip()
            result.append(match[1] + ' ' + tail[:200])
    return result


def outcome(result):
    """What the case itself reported, classified (KOPS, 2026-11-13).

    A skip and a witness of an unsupported configuration are not passes, and a
    failure is not a pass just because both scopes failed alike.
    """
    rc, lines = result
    text = ' '.join(lines)
    if any(token in text for token in ('SKIP', 'TCONF', 'CONF ', 'unsupported')):
        return 'skipped'
    if any(token.startswith(('FAIL', 'TFAIL', 'not ok')) for token in lines):
        return 'failed'
    if rc not in ('0', ''):
        return 'failed' if rc else 'passed'
    return 'passed' if lines else 'silent'


def observed(result):
    """Whether the case produced a record at all.

    A missing record and a quiet one used to be the same thing here: both come
    back as rc '' with no verdict lines, so two absent records were labelled
    'silent' and compared equal (KOPS, 2026-11-14). A genuinely quiet case has
    a return code - LTP prints rc 0 and no verdict line for several cases - so
    the return code is what tells them apart, not the verdict text.
    """
    return bool(result[0])


def compare(out, names, rounds, collected):
    """Write this run's comparison, from the collected (phase, case, side) results."""
    rows, differences = [], []
    for phase in passes(rounds):
        for name in names:
            left, right = collected[(phase, name, 'left')], collected[(phase, name, 'right')]
            left_outcome, right_outcome = outcome(left), outcome(right)
            rows.append(dict(phase=phase, case=name, left_rc=left[0], right_rc=right[0],
                             left_outcome=left_outcome, right_outcome=right_outcome,
                             left_lines=len(left[1]), right_lines=len(right[1]),
                             same=left == right))
            if left != right:
                differences.append(dict(
                    phase=phase, case=name, left_rc=left[0], right_rc=right[0],
                    now=phase,
                    left_outcome=left_outcome, right_outcome=right_outcome,
                    only_left=' | '.join(sorted(set(left[1]) - set(right[1])))[:300],
                    only_right=' | '.join(sorted(set(right[1]) - set(left[1])))[:300]))
    # The claim KOPS asks for: not "the two scopes agree" but "each scope gives
    # the result the case expects, before, during and after a publication".
    # Keyed by case AND side: a scope's baseline is its own plain run. Keyed
    # by name alone, the left row was compared against the right scope's
    # baseline - which is exactly the scopes-agree comparison KOPS's rule
    # exists to avoid (found 2026-11-13, in the rows the file showed as
    # changed while their own baseline could not have moved).
    baseline = {(name, side): (outcome(collected[('plain', name, side)]),
                               observed(collected[('plain', name, side)]))
                for name in names for side in ('left', 'right')}
    comparison = []
    for name in names:
        for phase in passes(rounds):
            for side in ('left', 'right'):
                record = collected[(phase, name, side)]
                now = outcome(record)
                base, base_seen = baseline[(name, side)]
                seen = observed(record) and base_seen
                comparison.append(dict(
                    case=name, phase=phase, side=side, outcome=now,
                    baseline=base, observed=seen,
                    # Two absent records are not agreement: the comparison has
                    # to rest on two records that exist.
                    unchanged=seen and now == base))
    with (out/'scope-correctness.csv').open('w', newline='') as stream:
        import csv as _csv
        writer = _csv.DictWriter(stream, fieldnames=list(comparison[0]))
        writer.writeheader()
        writer.writerows(comparison)
    import csv
    with (out/'cases.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (out/'cases-differences.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(differences[0]) if differences else
                                ['phase', 'case', 'left_rc', 'right_rc', 'only_left', 'only_right'])
        writer.writeheader()
        writer.writerows(differences)
    # main() needs these, and compare() used to write the files and return
    # nothing - a fresh two-arm run reached a NameError at the first use
    # (KOPS, 2026-11-14); --rederive returned early and never hit it.
    return rows, differences, comparison


def passes(rounds):
    """The passes one boot runs, in order.

    KOPS, 2026-11-13: a left/right pair inside the publication is not enough
    for a scope-correctness claim, because a fault touching both scopes would
    look equal. Each publication therefore gets a baseline before it and a
    pass after its rollback, and the three are compared.
    """
    result = ['plain']
    for index in range(rounds):
        result += ['published-%d' % index, 'rolledback-%d' % index]
    return result


def script(names, timeout, rounds, corpus='ltp'):
    """One boot: publish a variant into `left`, then run every case twice."""
    lines = [r'''exec 2>/output/controller.stderr
set -eu
bb=/bin/busybox
say() { $bb printf 'SCOPED_CASES %s\n' "$1" > /dev/ttyS0 2>/dev/null || :; }
$bb ln -s busybox /bin/sh
$bb stty -F /dev/ttyS0 raw -echo || :
$bb mkdir -p /data /sys/fs/cgroup /output /tmp /dev/shm
$bb mount -t tmpfs none /tmp
$bb mount -t tmpfs none /dev/shm
$bb losetup /dev/loop0 /disk.img
$bb mount -t ext4 /dev/loop0 /data
$bb ifconfig lo 127.0.0.1 up
$bb mount -t cgroup2 none /sys/fs/cgroup 2> /output/cgroup.stderr || echo 1 > /output/cgroup.rc
$bb mkdir -p /sys/fs/cgroup/left /sys/fs/cgroup/right
say cgroup-mounted
for side in changed image; do
 : > "/$side/image.tsv"
 for index in 0 1 2 3; do
  [ -f "/$side/$index/image.tsv" ] || continue
  $bb sed "s|^|$index/|" "/$side/$index/image.tsv" >> "/$side/image.tsv"
 done
done
say packages-merged
''']
    # The uncomposed control first: the same case pairs with no publication
    # in the boot, so a difference that every boot shows is not attributed to
    # a variant. Then the published pass.
    for phase in passes(rounds):
        # 'published-0' neither ends with 'published' nor contains '-published',
        # so the publication was silently skipped and the 'published' pass ran
        # with nothing published (found 2026-11-13).
        if phase.startswith('published-'):
            lines.append('/image-link --result /output/%s.transaction.json '
                         '--jit-metadata --cgroup /sys/fs/cgroup/left '
                         '/changed/image.tsv -- $bb sleep 1 > /output/%s.loader.log 2>&1 || :'
                         % (phase, phase))
            lines.append('echo $? > /output/%s.rc' % phase)
            lines.append('$bb printf "SCOPED_PHASE %s\\n" %s > /dev/ttyS0' % (phase, phase))
        for name in names:
            for side in ('left', 'right'):
                # The case runs as a member of its own cgroup, so its syscalls
                # go through that cgroup's composition.
                # The case's own exit status, from the process that ran it,
                # in its own cgroup. Joining the cgroup BEFORE the exec is what
                # puts the test's children in that scope too (KOPS, 2026-11-13).
                lines.append(
                    '$bb sh -c "echo \\$\\$ > /sys/fs/cgroup/%s/cgroup.procs; '
                    '/bin/busybox timeout %d /%s/%s" > /output/%s.%s.%s.out 2>&1 || :; '
                    'echo $? > /output/%s.%s.%s.rc'
                    % (side, timeout, corpus, name, phase, name, side, phase, name, side))
        lines.append("say cases-%s" % phase)
        if phase.startswith('published-'):
            # Detach, so the pass that follows runs with nothing published and
            # is the rolled-back baseline for this publication.
            lines.append('/image-link --result /output/%s.rollback.json '
                         '--jit-metadata --cgroup /sys/fs/cgroup/left /dev/null '
                         '> /output/%s.rollback.log 2>&1 || :' % (phase, phase))
            lines.append('$bb printf "SCOPED_ROLLEDBACK %s\\n" %s > /dev/ttyS0'
                         % (phase, phase))
    lines.append('$bb umount /data; $bb losetup -d /dev/loop0; say done\n')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--pair', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--cases', type=Path, required=True,
                        help='a directory holding <corpus>/<case> binaries as staged before')
    parser.add_argument('--corpus', default='ltp',
                        help='the subdirectory of --cases holding the binaries (ltp or kst)')
    parser.add_argument('--timeout', type=int, default=60)
    parser.add_argument('--rounds', type=int, default=1)
    parser.add_argument('--cases-subset', type=int, default=0,
                        help='run only the first N cases (0 = all), for a smoke boot')
    parser.add_argument('--match', action='append', default=[],
                        help='run only cases whose name contains this text (repeatable). '
                             'KOPS: a small set touching the changed paths first, then the '
                             'full corpus once')
    parser.add_argument('--rederive', action='store_true',
                        help='do not boot: recompute this run\'s comparison from the '
                             'retained guest/ output, with the current comparison code')
    args = parser.parse_args()
    tree, pair = args.tree.resolve(), json.loads(args.pair.read_text())
    out = tree/'raw/components'/args.run
    out.mkdir(parents=True, exist_ok=True)
    names = sorted(path.name for path in (args.cases/args.corpus).iterdir() if path.is_file())
    if args.match:
        names = [name for name in names if any(part in name for part in args.match)]
    if args.cases_subset:
        names = names[:args.cases_subset]
    if not names:
        raise SystemExit('no case matched; check --corpus and --match')
    files = {'image-link': tool_path('image-link'),
             'disk.img': tree/'inputs/workloads/e7/lower.img'}
    for name in names:
        files[args.corpus + '/' + name] = args.cases/args.corpus/name
    # A pair.json holds one class or several; each side publishes the union
    # of its components' packages, exactly as scoped.py stages them.
    components = pair.get('components') or [pair]
    changed = {component['holder']: next(
        version for version in component['versions']
        if version['release'] != component['versions'][0]['release']) for component in components}
    for index, component in enumerate(components):
        image = next(version for version in component['versions']
                     if version['release'] == component['versions'][0]['release'])
        for folder, version in (('changed', changed[component['holder']]), ('image', image)):
            package = json.loads((Path(version['candidate'])/'files.json').read_text())
            for name, path in package.items():
                source = Path(path)
                # The plan names its own object; keep that name exactly and
                # let the component's directory keep the names apart, the same
                # staging scoped.py uses.
                target = 'image.tsv' if name.startswith('image.tsv') else source.name
                files['%s/%d/%s' % (folder, index, target)] = source
    subprocess.run(['bash', '-n'], input=script(names, args.timeout, args.rounds, args.corpus),
                   text=True, check=True)
    collected = {}
    if args.rederive:
        # The comparison without the boot: the same code path over the run's
        # retained output. A comparison bug found after a run can then be
        # corrected and re-derived from the data that run actually produced,
        # rather than needing a second guest (2026-11-13).
        import gzip
        for phase in passes(args.rounds):
            for name in names:
                for side in ('left', 'right'):
                    def member(suffix, page=phase, case=name, scope=side):
                        path = out/'guest'/('%s.%s.%s.%s.gz' % (page, case, scope, suffix))
                        if not path.is_file():
                            return ''
                        return gzip.open(path, 'rt', errors='replace').read()
                    collected[(phase, name, side)] = (
                        member('rc').strip(),
                        verdicts(member('out'), tap=args.corpus == 'kst'))
        rows, differences, comparison = compare(out, names, args.rounds, collected)
        # The same guard as a fresh run: re-deriving from records that are
        # not there must not report success.
        changed = [row for row in comparison if row['unchanged'] is False]
        missing = [row for row in comparison if row['observed'] is False]
        print('%s: re-derived from retained output | outcome changed %d of %d | '
              'unobserved %d' % (args.run, len(changed), len(comparison), len(missing)))
        return 0 if not changed and not missing else 1

    # A boot that panics raises before the archive is written; without this the
    # run recorded nothing at all instead of reporting what it reached.
    incomplete = None
    with file_lock(tree/'.lock', fcntl.LOCK_SH):
        # The image is named before it boots, under the same SHARED lock the
        # boot itself holds, so the identity is the artifact measured.
        image = tree/'inputs'/'aot.bzImage'
        stat = image.stat() if image.is_file() else None
        (out/'images.json').write_text(json.dumps(dict(aot=dict(
            size=stat.st_size if stat else None,
            mtime=datetime.fromtimestamp(stat.st_mtime, timezone.utc)
            .isoformat(timespec='seconds') if stat else None)), indent=1) + '\n')
        try:
            guest(out/'staging', out, tree/'inputs/aot.bzImage', files,
                  script(names, args.timeout, args.rounds, args.corpus), 'guest',
                  memory_mib=8192, retire_staging=True,
                  timeout_seconds=max(3600, len(names)*args.timeout*4))
        except RuntimeError as error:
            if 'guest incomplete' not in str(error):
                raise
            incomplete = str(error)
            (out/'incomplete.json').write_text(json.dumps({'reason': incomplete}) + '\n')
    # An incomplete boot raised before the archive was written, so there may be
    # no archive at all - or a stale one from a reused directory. Read neither:
    # record every case as uncollected, which compare() renders as unobserved,
    # so the run reports what it reached instead of crashing here or, worse,
    # reading another run's results.
    for phase in passes(args.rounds):
        for name in names:
            for side in ('left', 'right'):
                collected[(phase, name, side)] = ('', [])
    if incomplete is None:
        archive = tarfile.open(out/'guest-output.tar.gz')
        for phase in passes(args.rounds):
            for name in names:
                for side in ('left', 'right'):
                    def member(suffix):
                        try:
                            return archive.extractfile('./%s.%s.%s.%s' % (phase, name, side, suffix)) \
                                .read().decode(errors='replace')
                        except KeyError:
                            return ''
                    collected[(phase, name, side)] = (member('rc').strip(),
                                                       verdicts(member('out'), tap=args.corpus == 'kst'))
        archive.close()

    rows, differences, comparison = compare(out, names, args.rounds, collected)
    cases = len(names) * len(passes(args.rounds))
    changed = [row for row in comparison if row['unchanged'] is False]
    missing = [row for row in comparison if row['observed'] is False]
    print('unobserved %d of %d' % (len(missing), len(comparison)))
    print('case runs %d identical %d differing %d | outcome changed %d of %d '
          '(passed %d failed %d skipped %d silent %d)' %
          (cases, sum(row['same'] for row in rows), len(differences), len(changed),
           len(comparison),
           sum(row['outcome'] == 'passed' for row in comparison),
           sum(row['outcome'] == 'failed' for row in comparison),
           sum(row['outcome'] == 'skipped' for row in comparison),
           sum(row['outcome'] == 'silent' for row in comparison)))
    # A run passes when no case changed outcome against its own baseline: a
    # difference in the verdict text alone is reported but is not the claim.
    return 0 if (incomplete is None and not changed and not missing) else 1


if __name__ == '__main__':
    sys.exit(main())