"""Case study 1's throughput arm: `init_on_alloc` bound to one process.

The case asks whether a machine-wide configuration can be bound to one
process while every other process keeps the machine's value at unchanged
throughput. `analysis.md` measured that for `vm.mmap_min_addr` with a
synthetic mapping workload and set `init_on_alloc` aside because an anonymous
fault carries `__GFP_ZERO`: both arms read a zeroed page, so that workload
cannot see the knob at all.

A page-cache workload can see it. `post_alloc_hook`
(`kernel/mm/page_alloc.c:1807`) zeroes a freshly allocated page when
`want_init_on_alloc(gfp_flags)` is true, and that is
`static_branch_maybe(CONFIG_INIT_ON_ALLOC_DEFAULT_ON, init_on_alloc)` or
`flags & __GFP_ZERO` (`include/linux/mm.h:4697`). This image has
`CONFIG_INIT_ON_ALLOC_DEFAULT_ON` unset, so for a page allocated without
`__GFP_ZERO` the only source of `init` is the static key. tmpfs allocates its
page-cache folios with `mapping_gfp_mask()` = `GFP_HIGHUSER_MOVABLE`
(`fs/inode.c:291`), which carries no `__GFP_ZERO`; an anonymous fault uses
`GFP_HIGHUSER_MOVABLE | __GFP_ZERO` and does. So writing tmpfs pages is the
path where the knob is both present and reachable from userspace.

The bodies: `--constant-global=init_on_alloc:1` replaces the integer load of
that static key with 1, so `init` is true for every page this process tree
allocates. Verified on this tree with `llvm-dis-18`: the generic body has
`load volatile i32, ptr @init_on_alloc` where the specialized body has
`icmp sgt i32 1, 0`, and nothing else in `post_alloc_hook` differs.

The workload: PostgreSQL on tmpfs, run in the foreground so it stays in the
loader's process tree. Each transaction inserts 500 rows and truncates the
relation, which frees the pages and forces the next transaction to allocate
them again — a bounded-size, steady-state stream of page-cache allocations
that the knob makes more expensive. The client (`pgbench`) is a sibling of
the loader, so it is the case's unbound peer.

usage (queue it, a boot is minutes):
  python3 experiments/case1-per-process-config/throughput.py --tree T --raw R \\
      codegen|run|report [--arms machine,process] [--boots N]
"""
import argparse
import ast
import csv
import gzip
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCE = ROOT/'experiments/usecases/uc1-specialized/codegen/e2-whole-chain/source.py'
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution import applications as apps  # noqa: E402

LOADER = Path('/workspaces/.agent-state/toolchain/llvm-bpf/bin/image-link')
CONFIG = HERE/'throughput.config'
SCOPE = 'case1-throughput'
APPLICATIONS = Path('/workspaces/store/apps/static')

ARMS = {
    # The image's own body, nothing bound: what Linux gives today.
    'machine': dict(bind=False),
    # The bound body published for the server's process tree.
    'process': dict(bind=True),
}

# One transaction allocates a fresh set of relation pages on tmpfs and then
# frees them, so the next one allocates again: page-cache churn at a size the
# guest can hold for the whole measured window.
#
# The guest is 6 GiB and /tmp names its own size. `guest()` defaults to 2 GiB
# and a size-less tmpfs takes half of RAM, so /tmp was 1 GiB — exactly
# PostgreSQL's default `max_wal_size`. The WAL reached its first recycle
# boundary at 1.9 s of a 30 s window, the next segment's write found no space,
# and the server died with `PANIC: could not write to file
# "pg_wal/xlogtemp...": No space left on device` (2026-11-18 17:52 and 21:14,
# every arm). A window that stops early still prints a rate, for the part it
# covered and not for the workload; `window()` now reports that length with it.
GUEST_MIB = 6144
TMPFS = 'size=3G'
WORK = '''INSERT INTO ins SELECT g, repeat('x', 100) FROM generate_series(1, 500) g;
TRUNCATE ins;
'''
CREATE = 'CREATE TABLE ins(a int, b text);\n'

# The server line is the arm's only difference: the bound arm prefixes the
# same command with the loader, whose own pid is the tree's root.
POSTGRES = ("su -s /bin/sh -c 'exec postgres -D /tmp/pg/data -k /tmp/pg/socket "
            "-h 127.0.0.1 -c shared_buffers=128MB -c fsync=on' postgres")


def command(raw, name, arguments):
    import subprocess
    raw.mkdir(parents=True, exist_ok=True)
    with (raw/(name+'.log')).open('w') as stream:
        stream.write(json.dumps(list(map(str, arguments)))+'\n')
        stream.flush()
        subprocess.run(list(map(str, arguments)), stdout=stream,
                       stderr=subprocess.STDOUT, check=True)


def codegen(tree, raw):
    """Both bodies from one source: `generic` keeps the key, `specialized` folds it."""
    for arm in ('generic', 'specialized'):
        command(raw, 'codegen-generate-'+arm,
                [sys.executable, SOURCE, '--tree', tree, '--config', CONFIG,
                 '--scope', SCOPE, '--arm', arm, 'generate'])
    command(raw, 'codegen-package',
            [sys.executable, SOURCE, '--tree', tree, '--config', CONFIG,
             '--scope', SCOPE, 'package'])


def staged(tree):
    """The bound body's export, by the names its own files.json states."""
    export = tree/'inputs/usecases'/SCOPE/'specialized/package/export'
    return {'candidate/'+name: Path(source)
            for name, source in json.loads((export/'files.json').read_text()).items()}


def window(folder, name):
    """pgbench's own report of one client window: tps, duration, its own length.

    A window that stopped early (the guest's tmpfs filled, PostgreSQL PANICed)
    still prints a `tps =` line for the part it ran. `duration` is what the
    window was asked for and `seconds` is the length pgbench actually covered,
    so a rate can never stand for a window that did not happen.
    """
    path = folder/'run'/SCOPE/(name+'.txt.gz')
    out = dict(rate='', duration='', seconds='')
    if not path.is_file():
        return out
    transactions = 0
    for line in gzip.decompress(path.read_bytes()).decode().splitlines():
        if line.startswith('tps = ') and '(without initial connection time)' in line:
            out['rate'] = float(line.split()[2])
        elif line.startswith('duration: '):
            out['duration'] = int(line.split()[1])
        elif line.startswith('number of transactions actually processed: '):
            transactions = int(line.split(': ')[1])
    # pgbench prints a rate, not a length; the rate is transactions over the
    # seconds it actually ran, so that quotient is the window it measured.
    if out['rate'] and transactions:
        out['seconds'] = round(transactions/out['rate'], 2)
    return out


def read_rate(folder, name):
    """pgbench's own reported tps for one client window, or ''."""
    return window(folder, name)['rate']


# The postgres account the bundle's own launch text creates; SETUP gives the
# guest only root, and `su` needs a named user to drop to.
ACCOUNT = """grep -q '^postgres:' /etc/passwd || echo 'postgres:x:1000:1000:postgres:/tmp/pg:/bin/sh' >> /etc/passwd
grep -q '^postgres:' /etc/group || echo 'postgres:x:1000:' >> /etc/group"""


def launch_text(bound, warm, duration):
    """The guest controller; only the server's own line differs by arm.

    The loader execs the server, so the loader's pid is the process tree's
    root and the postmaster it forks is inside that tree. The client runs in
    the controller shell, which is not in the tree, so it is the unbound peer.
    The server stays in the foreground: a postmaster that daemonized would
    leave the tree and the rule would stop applying.
    """
    server = '/bin/busybox sh /server.sh'
    if bound:
        # `$$` inside `sh -c` is that shell's own pid, and `exec` keeps it, so
        # the loader's pid is the tree's root: the postmaster it forks is a
        # child of that pid, and every backend descends from it.
        server = ("/bin/busybox sh -c 'exec /image-link "
                  "--result /output/publication.json --process-tree $$ "
                  "/candidate/image.tsv -- /server.sh'")
    return '\n'.join([
        apps.SETUP,
        # SETUP mounts a size-less tmpfs, which takes half of the guest's RAM;
        # the WAL of a 30 s window is larger than that.
        '/bin/busybox mount -o remount,' + TMPFS + ' /tmp',
        'export LD_LIBRARY_PATH="$(/bin/busybox cat /library-path)"',
        ACCOUNT,
        'mkdir -p /tmp/pg/data /tmp/pg/socket',
        'chown -R postgres /tmp/pg',
        "su -s /bin/sh -c 'initdb -L /usr/local/pgsql/share -D /tmp/pg/data "
        "--no-locale -A trust' postgres > /output/database-init.txt 2>&1",
        '( ' + server + ' > /output/database-server.log 2>&1 ) &',
        'loader=$!',
        'echo "$loader" > /output/database-server.pid',
        # The postmaster creates its unix socket last, after the buffer pool
        # and the WAL are up, so the socket's existence is the readiness
        # signal and costs no failed connection attempt.
        'ready=0',
        'for attempt in $(/bin/busybox seq 1 900); do',
        '  if [ -S /tmp/pg/socket/.s.PGSQL.5432 ]; then ready=1; break; fi',
        '  if ! /bin/busybox kill -0 "$loader" 2>/dev/null; then break; fi',
        '  /bin/busybox sleep 0.1',
        'done',
        'echo "$ready" > /output/database-ready',
        'pgbench -h /tmp/pg/socket -U postgres -d postgres -f /create.sql -t 1 -n '
        '> /output/database-create.txt 2>&1',
        'pgbench -h /tmp/pg/socket -U postgres -d postgres -f /work.sql -c4 -j2 -T@WARM@ -n '
        '> /output/database-warm.txt 2>&1',
        'pgbench -h /tmp/pg/socket -U postgres -d postgres -f /work.sql -c4 -j2 -T@DURATION@ -n '
        '> /output/database.txt 2>/output/database.stderr',
        "su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -m fast -w stop' postgres "
        '> /output/database-stop.txt 2>&1',
        'wait "$loader" || true',
        'echo done > /output/done',
        'echo 0 > /output/launch.rc',
    ]).replace('@WARM@', str(warm)).replace('@DURATION@', str(duration)) + '\n'


def files_for(tree, raw, folder, bound):
    """The application bundle, its library path, the scripts, and the body."""
    files = apps.application_files(APPLICATIONS, ['database'], 'postgres')
    folder.mkdir(parents=True, exist_ok=True)
    (folder/'create.sql').write_text(CREATE)
    (folder/'work.sql').write_text(WORK)
    (folder/'library-path').write_text(apps.runtime_library_path(files) + '\n')
    (folder/'server.sh').write_text('#!/bin/sh\n' + POSTGRES + '\n')
    files['create.sql'] = folder/'create.sql'
    files['work.sql'] = folder/'work.sql'
    files['library-path'] = folder/'library-path'
    files['server.sh'] = folder/'server.sh'
    if bound:
        files.update(staged(tree))
        files['image-link'] = LOADER
    return files


def run_arm(tree, raw, arm, boots, warm, duration, image='native'):
    from tools.kvm_guest import guest
    rows = []
    for index in range(boots):
        folder = raw/arm/('boot-%02d' % index)
        folder.mkdir(parents=True, exist_ok=True)
        bound = ARMS[arm]['bind']
        (folder/'launch.sh').write_text(launch_text(bound, warm, duration))
        files = files_for(tree, raw, folder, bound)
        guest(folder, folder/'run', tree/('inputs/'+image+'.bzImage'), files,
              (folder/'launch.sh').read_text(), SCOPE, memory_mib=GUEST_MIB,
              kernel_args='pti=off',
              retire_staging=True,
              staging_root=Path('/var/tmp/case1-throughput-staging')/image/arm/('boot-%02d' % index))
        publication = folder/'run'/SCOPE/'publication.json.gz'
        measured = window(folder, 'database')
        row = dict(arm=arm, boot=index, warm_rate=read_rate(folder, 'database-warm'),
                   measured_rate=measured['rate'],
                   seconds=measured['seconds'], duration=measured['duration'],
                   publication=(json.dumps(json.loads(gzip.decompress(publication.read_bytes())))
                                if publication.is_file() else None))
        rows.append(row)
        print(json.dumps({k: row[k] for k in ('arm', 'boot', 'warm_rate', 'measured_rate', 'seconds')}),
              flush=True)
    return rows


def receipt(text):
    """A stored publication receipt; earlier runs wrote Python's repr."""
    try:
        return json.loads(text)
    except ValueError:
        return ast.literal_eval(text)


def summarize(raw):
    """Median measured tps per arm and the interval the case reports."""
    path = raw/'throughput.csv'
    rows = list(csv.DictReader(path.open())) if path.is_file() else []
    out = []
    for arm in dict.fromkeys(row['arm'] for row in rows):
        mine = sorted(float(row['measured_rate']) for row in rows
                      if row['arm'] == arm and row['measured_rate'])
        if not mine:
            out.append(dict(arm=arm, boots=0, median='', iqr='', publication=''))
            continue
        # With one boot the two halves of an interval are empty; report the
        # boot's own value as the interval rather than raising.
        half = len(mine)//2
        low = statistics.median(mine[:half]) if half else mine[0]
        high = statistics.median(mine[half+len(mine) % 2:]) if half else mine[0]
        # The rate is the arm's evidence only when the arm's own receipt says
        # the rule bound: a body that loaded but never published leaves the
        # process running native code, and its rate is not the bound rate.
        receipts = [receipt(row['publication']) for row in rows
                    if row['arm'] == arm and row['publication'] not in ('', 'None')]
        # A window that stopped early reports the rate of the part it ran. The
        # covered and asked-for lengths are printed beside the rate, so a rate
        # is never read as evidence for a window that did not happen.
        boot_rows = [row for row in rows if row['arm'] == arm and row['measured_rate']]
        covered = ','.join(str(row.get('seconds', '')) for row in boot_rows)
        asked = ','.join(str(row.get('duration', '')) for row in boot_rows)
        out.append(dict(arm=arm, boots=len(mine),
                        median='%.2f' % statistics.median(mine),
                        iqr='%.2f-%.2f' % (low, high),
                        seconds=covered, asked=asked,
                        publication=len(receipts),
                        attempted=sum(1 for r in receipts if r.get('publication_attempted')),
                        linked=','.join(str(r.get('linked_entries', '')) for r in receipts),
                        loaded=','.join('%d/%d' % (r.get('loaded_programs', {}).get('verified', 0),
                                                   r.get('loaded_programs', {}).get('trusted', 0))
                                        for r in receipts)))
    write_csv(raw/'arms.csv', out)
    return out


def write_csv(path, rows):
    if not rows:
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--arms', default='machine,process')
    parser.add_argument('--boots', type=int, default=3)
    parser.add_argument('--image', choices=('native', 'aot'), default='native')
    parser.add_argument('--warm', type=int, default=10)
    parser.add_argument('--duration', type=int, default=30)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('phase', nargs='?', default='run',
                        choices=('codegen', 'prepare', 'run', 'report'))
    args = parser.parse_args()
    tree, raw = args.tree.resolve(), args.raw.resolve()
    if args.phase == 'prepare':
        commands = [[str(sys.executable), str(SOURCE), '--tree', str(tree),
                     '--config', str(CONFIG), '--scope', SCOPE, '--arm', 'specialized', phase]
                    for phase in ('generate', 'package')]
        if args.dry_run:
            print(json.dumps(dict(commands=commands, component='sk_alloc',
                source=str(tree/'inputs/linked-ir.preopt.bc'), image_build=False)))
            return
        for index, argv in enumerate(commands):
            command(raw, 'prepare-specialized-'+str(index), argv)
        return
    if args.dry_run:
        print(json.dumps(dict(phase=args.phase, tree=str(tree), raw=str(raw),
                              image=args.image, arms=args.arms, boots=args.boots)))
        return
    raw.mkdir(parents=True, exist_ok=True)
    if args.phase == 'codegen':
        codegen(tree, raw)
        return
    if args.phase == 'report':
        for row in summarize(raw):
            print(json.dumps(row), flush=True)
        return
    arms = args.arms.split(',')
    path = raw/'throughput.csv'
    kept = [row for row in csv.DictReader(path.open()) if row['arm'] not in set(arms)] \
        if path.is_file() else []
    rows = kept + [row for arm in arms
                   for row in run_arm(tree, raw, arm, args.boots, args.warm, args.duration,
                                      args.image)]
    write_csv(path, rows)
    for row in summarize(raw):
        print(json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
