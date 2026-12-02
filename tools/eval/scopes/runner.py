"""Case study 1: a whole-machine configuration bound to one process.

The case (docs/case-studies.md §1) is that a configuration Linux can only hold
machine-wide is bound to one process, while every other process keeps the
machine's own value. This runner reuses, and does not reimplement:

- codegen: `tools/eval/specialization/source.py`
  with this directory's `config.json`, whose `assumption` names a scalar
  global (`init_on_alloc`) and the value to freeze into the body;
- binding: `runtime/link/image_link.c` `--process-tree PID` and `--cgroup`,
  which publish a rule the kernel evaluates per call
  (`kernel/ebpfos/kernel_rule.c` `ebpfos_rule_resolve`);
- boot: `tools.kvm_guest.guest`; arms run one boot each unless `--boots`.

    python3 tools/eval/scopes/runner.py --tree <tree> \\
        --raw <raw> [--boots N] [--arms machine-off,process-on] [--codegen]

Each arm writes `<raw>/<arm>/boot-NN/` with the guest's own `run/case1/`
receipts and one row per worker in `<raw>/claim.csv`: complete operations,
wall ns/op, and the read-after-allocation result, so the case's claim
(selected takes the bound value, peer keeps the machine value) is read from the
same table for every arm.

The measured values come from the body the process runs under, never from the
workload: the same static binary reports how many pages the allocator handed
back already zero and how many still held a previous writer's bytes.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT/'experiments/case1-per-process-config'
SOURCE = ROOT/'tools/eval/specialization/source.py'
sys.path.insert(0, str(ROOT))
from tools.eval.scopes import debug_body
# The published loader is the toolchain's own build, the same binary the live
# transaction loads with; the tree keeps an older copy.
from tools.toolchain import HOME as TOOLCHAIN_HOME

LOADER = TOOLCHAIN_HOME/'llvm-bpf/bin/image-link'

# Allocate, dirty, free, allocate again, and record what the allocator gave
# back before this worker wrote it. Under init_on_alloc the fresh page is
# zeroed; under the machine value it may still hold the earlier bytes.
WORKLOAD = r'''#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#define ROUNDS 20000
static inline uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
 return (uint64_t)t.tv_sec*1000000000ull+(uint64_t)t.tv_nsec;}
/* A low mapping is refused below vm.mmap_min_addr, and CAP_SYS_RAWIO is what
   lets this process past that check. Dropping to an unprivileged uid removes
   it, so the answer comes from the body the kernel ran for this process:
   `low_ok` is 1 exactly when that body held a value below the address asked
   for: the address is page 0, the only page-aligned address below the
   image's 4096, so `4096 > 0` takes the capability check and `0 > 0` does
   not. The loop below is the throughput arm and does not depend on the
   knob. */
int main(int argc,char **argv){
 const char *name = argc>1?argv[1]:"worker";
 if (getuid() == 0 && setgid(65534)) return 2;
 if (getuid() == 0 && setuid(65534)) return 2;
 char *low = mmap((void *)0, 4096, PROT_READ|PROT_WRITE,
                  MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE, -1, 0);
 int low_ok = low != MAP_FAILED;
 int low_errno = low_ok ? 0 : errno;
 if (low_ok) munmap(low, 4096);
 volatile unsigned sink = 0;
 char *blocks[256];
 for (int i = 0; i < 256; ++i) {
  blocks[i] = mmap(NULL, 16384, PROT_READ|PROT_WRITE,
                   MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
  if (blocks[i] == MAP_FAILED) return 3;
  blocks[i][0] = (char)i;
 }
 uint64_t start = now();
 for (int round = 0; round < ROUNDS; ++round) {
  char *b = blocks[round & 255];
  b[4096] = (char)round;
  sink += (unsigned char)b[4096];
  b[8192] = b[0];
 }
 uint64_t elapsed = now()-start;
 for (int i = 0; i < 256; ++i) munmap(blocks[i], 16384);
 printf("worker,%s,%d,%d,%d,%llu,%u,%d\n", name, ROUNDS, low_ok, low_errno,
        (unsigned long long)elapsed, (unsigned)sink, (int)getuid());
 return 0;
}
'''

FILES_WORKLOAD = r'''#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <unistd.h>
#define ROUNDS 500
#define THREADS 8
/* Creating a file makes the kernel allocate an inode and instantiate a
   dentry, which is the path the rule's operations owner is created on. ROS 2
   creates files from many threads at once; the arm does the same, since a
   refcount defect on that path needs two tasks on it. */
static const char *worker_name;
static unsigned opened[THREADS], failed[THREADS];
static void *create_files(void *arg) {
  long thread = (long)arg;
  char path[64];
  for (int round = 0; round < ROUNDS; ++round) {
    snprintf(path, sizeof path, "/tmp/%s-%ld-%d", worker_name, thread, round);
    int fd = open(path, O_CREAT | O_WRONLY | O_TRUNC, 0600);
    if (fd < 0) { ++failed[thread]; continue; }
    if (write(fd, "x", 1) != 1) ++failed[thread];
    close(fd);
    ++opened[thread];
    /* Every fourth round keeps its file, so dentries stay instantiated and
       the owner is put while other threads still resolve it. */
    if (round % 4) unlink(path);
  }
  return 0;
}
int main(int argc, char **argv) {
  pthread_t threads[THREADS];
  unsigned total_opened = 0, total_failed = 0;
  worker_name = argc > 1 ? argv[1] : "worker";
  for (long i = 0; i < THREADS; ++i) pthread_create(&threads[i], 0, create_files, (void *)i);
  for (int i = 0; i < THREADS; ++i) pthread_join(threads[i], 0);
  for (int i = 0; i < THREADS; ++i) { total_opened += opened[i]; total_failed += failed[i]; }
  printf("files,%s,%d,%u,%u\\n", worker_name, ROUNDS*THREADS, total_opened, total_failed);
  return 0;
}
'''

# tmpfs files, so the read path reaches shmem_get_folio_gfp - the function
# the debug arm's checked body replaces. The guest root is ramfs, which never
# takes that path, so the workload mounts its own tmpfs first.
SHMEM_WORKLOAD = r'''#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
#include <sys/mount.h>
#include <unistd.h>
#define ROUNDS 200
#define THREADS 8
#define SIZE 65536
static const char *worker_name;
static unsigned read_bytes[THREADS], failed[THREADS];
static void *read_pages(void *arg) {
  long thread = (long)arg;
  char path[64];
  static char buffer[SIZE];
  for (int round = 0; round < ROUNDS; ++round) {
    snprintf(path, sizeof path, "/shmem/%s-%ld-%d", worker_name, thread, round);
    int fd = open(path, O_CREAT | O_RDWR | O_TRUNC, 0600);
    if (fd < 0) { ++failed[thread]; continue; }
    if (write(fd, buffer, SIZE) != SIZE) ++failed[thread];
    close(fd);
    fd = open(path, O_RDONLY);
    if (fd < 0) { ++failed[thread]; continue; }
    ssize_t got = read(fd, buffer, SIZE);
    if (got != SIZE) ++failed[thread]; else read_bytes[thread] += got;
    close(fd);
    unlink(path);
  }
  return 0;
}
int main(int argc, char **argv) {
  pthread_t threads[THREADS];
  unsigned total_read = 0, total_failed = 0;
  worker_name = argc > 1 ? argv[1] : "worker";
  if (mount("none", "/shmem", "tmpfs", 0, "size=64m")) { perror("mount"); return 3; }
  for (long i = 0; i < THREADS; ++i) pthread_create(&threads[i], 0, read_pages, (void *)i);
  for (int i = 0; i < THREADS; ++i) pthread_join(threads[i], 0);
  for (int i = 0; i < THREADS; ++i) { total_read += read_bytes[i]; total_failed += failed[i]; }
  printf("shmem,%s,%d,%u,%u\\n", worker_name, ROUNDS*THREADS, total_read, total_failed);
  return 0;
}
'''

# Each arm: what the image holds, and what a rule binds.
# `machine` is the value the boot gives every process through the machine-wide
# setting; `None` keeps the image's own 4096. The bound arm's body carries 0
# regardless, so `process-on` asks for a low mapping with the machine value
# refusing it.
ARMS = {
    'machine-off': dict(bind=None, machine=None),
    'machine-on': dict(bind=None, machine=0),
    'process-on': dict(bind='process', machine=None),
    'process-on-cgroup': dict(bind='cgroup', machine=None),
    # Same rule as process-on; the workload creates files, which is what the
    # application arm does and what the mapper workload never did.
    'process-touch': dict(bind='process', machine=None, workload='files'),
    # The same arm with the guest's loglevel raised, so the first refcount
    # warning that precedes the oops prints its own stack.
    'process-on-loud': dict(bind='process', machine=None, loglevel=True),
    'machine-off-loud': dict(bind=None, machine=None, loglevel=True),
    # The debug arm's reading, without a debug check: panic_on_warn is a
    # writable sysctl, so this arm proves that a warning ends the boot while
    # the machine-value arm only logs the same one. The bound form folds the
    # same switch into one process's body.
    'panic-on-warn': dict(bind=None, machine=None, panic_on_warn=1),
    # The debug arm: the checked body bound to one process, which reads tmpfs
    # files so the read path takes shmem_get_folio_gfp. The peer does the same
    # work on the image's body.
    'debug-on': dict(bind='process', machine=None, workload='shmem',
                     usecase='debug-on'),
}

SETUP = '\n'.join([
    '/bin/busybox ln -s busybox /bin/sh',
    '/bin/busybox mkdir -p /tmp /shmem /sys/fs/cgroup',
    '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup',
    '/bin/busybox mkdir -p /sys/fs/cgroup/selected',
    ''])


def command(raw, name, arguments):
    raw.mkdir(parents=True, exist_ok=True)
    with (raw/(name+'.log')).open('w') as stream:
        stream.write(json.dumps(list(map(str, arguments)))+'\n')
        stream.flush()
        subprocess.run(list(map(str, arguments)), stdout=stream,
                       stderr=subprocess.STDOUT, check=True)


def codegen(tree, raw, arms):
    """Generate and package the bodies from one source with this case's config."""
    # source.py produces both bodies from one root: `generic` keeps the
    # image's own value, `specialized` freezes the case's value into it.
    for arm in ('generic', 'specialized'):
        command(raw, 'codegen-generate-'+arm, [sys.executable, SOURCE, '--tree', tree,
                                              '--config', HERE/'config.json',
                                              '--scope', 'case1', '--arm', arm,
                                              'generate'])
    command(raw, 'codegen-package', [sys.executable, SOURCE, '--tree', tree,
                                     '--config', HERE/'config.json',
                                     '--scope', 'case1', 'package'])


def workload(raw, kind='maps'):
    """The guest binary for one arm's work: mapping memory or creating files."""
    raw.mkdir(parents=True, exist_ok=True)
    source, binary = raw/('workload-'+kind+'.c'), raw/('workload-'+kind+'.bin')
    source.write_text(SHMEM_WORKLOAD if kind == 'shmem' else
                      FILES_WORKLOAD if kind == 'files' else WORKLOAD)
    command(raw, 'workload-build-'+kind,
            ['clang-18', '-static', '-O2', '-pthread', source, '-o', binary])
    return binary


def launch(arm):
    """The guest's controller script for one arm.

    The peer runs first, outside any selection. For a process rule the
    selected worker's shell states its own pid and then becomes `image-link`
    without a new pid, so the tree root is the loader itself and its forked
    workload child is inside the tree. A cgroup arm joins the child to the
    cgroup before exec, as the loader already does.
    """
    bind = ARMS[arm]['bind']
    machine = ARMS[arm]['machine']
    kind = ARMS[arm].get('workload', 'maps')
    worker = '/workload-' + kind
    setting = ('' if machine is None else
               'echo ' + str(machine) + ' > /proc/sys/vm/mmap_min_addr\n')
    if ARMS[arm].get('panic_on_warn') is not None:
        setting += ('echo ' + str(ARMS[arm]['panic_on_warn']) +
                    ' > /proc/sys/kernel/panic_on_warn\n')
    # Every arm records what the kernel reports, so a reader never has to
    # infer the machine value from the arm's name.
    readback = '/bin/busybox cat /proc/sys/vm/mmap_min_addr > /output/mmap-min-addr\n'
    peer = (setting + readback + worker +
            ' peer > /output/peer.csv 2> /output/peer.stderr\n')
    if not bind:
        selected = (worker + ' selected > /output/selected.csv '
                    '2> /output/selected.stderr\necho $? > /output/selected.rc\n')
    elif bind == 'process':
        # image-link takes its options before the plan, and the tree root is
        # this shell, which becomes the loader; the workload it forks is
        # inside that tree.
        selected = ('/bin/busybox sh -c \'exec /image-link '
                    '--result /output/publication.json --process-tree $$ '
                    '/candidate/image.tsv -- ' + worker + " selected' "
                    '> /output/selected.csv 2> /output/selected.stderr\n'
                    'echo $? > /output/selected.rc\n')
    else:
        selected = ('/image-link --result /output/publication.json '
                    '--cgroup /sys/fs/cgroup/selected /candidate/image.tsv '
                    '-- ' + worker + ' selected > /output/selected.csv '
                    '2> /output/selected.stderr\necho $? > /output/selected.rc\n')
    return SETUP + peer + selected + '/bin/busybox dmesg > /output/dmesg\nexit 0\n'


def read_worker(folder, worker):
    """One worker's row, or the exact reason it has none."""
    path = folder/(worker+'.csv.gz')
    if not path.is_file():
        return dict(status='missing', operations='', low_ok='', low_errno='',
                    elapsed_ns='', sink='', uid='', created='', create_failed='',
                    ns_per_operation='')
    text = gzip.decompress(path.read_bytes()).decode()
    # The maps workload prints `worker,...`; the files workload prints
    # `files,...`. Either way the second field names the arm's worker.
    rows = [row for row in csv.reader(text.splitlines())
            if len(row) >= 2 and row[1] == worker]
    if not rows:
        return dict(status='no-row', operations='', low_ok='', low_errno='',
                    elapsed_ns='', sink='', uid='', created='', create_failed='',
                    ns_per_operation='')
    if rows[0][0] == 'files':
        kind, _, rounds, opened, failed = rows[0][:5]
        return dict(status='ok', operations=rounds, low_ok='', low_errno='',
                    elapsed_ns='', sink='', uid='',
                    created=opened, create_failed=failed,
                    ns_per_operation='')
    if rows[0][0] == 'shmem':
        # The debug arm's workload: rounds, bytes read, failures.
        kind, _, rounds, read, failed = rows[0][:5]
        return dict(status='ok', operations=rounds, low_ok='', low_errno='',
                    elapsed_ns='', sink='', uid='',
                    created=read, create_failed=failed, ns_per_operation='')
    _, _, operations, low_ok, low_errno, elapsed, sink, uid = rows[0][:8]
    return dict(status='ok', operations=operations, low_ok=low_ok,
                low_errno=low_errno, elapsed_ns=elapsed, sink=sink, uid=uid,
                ns_per_operation='%.1f' % (int(elapsed)/max(int(operations), 1)))


def read_boot(folder):
    run = folder/'run'/'case1'
    row = dict(arm=folder.parent.name, boot=folder.name)
    for name in ('publication.json', 'publication.rc', 'selected.rc',
                 'mmap-min-addr', 'launch.rc'):
        path = run/(name+'.gz')
        # One key form for both separators, so a reader names a column once.
        row[name.replace('.', '_').replace('-', '_')] = (
            gzip.decompress(path.read_bytes()).decode().strip()
            if path.is_file() else '')
    for worker in ('peer', 'selected'):
        worker_row = read_worker(run, worker)
        row[worker+'_status'] = worker_row.pop('status')
        row.update({worker+'_'+key: value for key, value in worker_row.items()})
    return row


def staged_files(tree, config, usecase=None):
    """An arm's export, by the names and paths its files.json states.

    The export's own files are symlinks into prepared/; files.json names the
    real file behind each, so both the boot and the application stage what
    the plan points at. `usecase` names a second export (the debug arm's own
    checked body); the case's bound arm is the default.
    """
    export = tree/'inputs/usecases/case1'/(usecase or config['bound_arm'])/'package/export'
    return {'candidate/'+name: Path(source)
            for name, source in json.loads((export/'files.json').read_text()).items()}


def run_arm(tree, raw, arm, boots, image='native', workload_binary=None):
    from tools.kvm_guest import guest
    config = json.loads((HERE/'config.json').read_text())
    kind = ARMS[arm].get('workload', 'maps')
    binary = workload_binary if workload_binary is not None else workload(raw, kind)
    script = launch(arm)
    rows = []
    for index in range(boots):
        folder = raw/arm/('boot-%02d' % index)
        folder.mkdir(parents=True, exist_ok=True)
        (folder/'launch.sh').write_text(script)
        files = {'workload-'+kind: binary,
                 'image-link': LOADER}
        files.update(staged_files(tree, config, ARMS[arm].get('usecase')))
        # Boots at loglevel=3, which suppresses WARN; a later argument wins.
        # WARN is KERN_WARNING, level 4, and printk drops `level >=
        # console_loglevel` (kernel/printk/printk.c:1289), so the console has
        # to be above 4 for that line to appear at all.
        kernel_args = 'pti=off' + (' loglevel=7' if ARMS[arm].get('loglevel') else '')
        guest(folder, folder/'run', tree/('inputs/'+image+'.bzImage'), files, script,
              'case1', kernel_args=kernel_args, retire_staging=True,
              staging_root=Path('/var/tmp/case1-staging')/image/arm/('boot-%02d' % index))
        rows.append(read_boot(folder))
    return rows


def middle(values):
    """The median of already-ordered values."""
    half = len(values)//2
    return (values[half] if len(values) % 2 else
            (values[half-1] + values[half]) / 2)


def quarter(values):
    """Median and the interquartile range of one arm's numbers.

    The halves exclude the median when the count is odd, so no boot is
    counted twice and no boundary is invented.
    """
    ordered = sorted(values)
    half = len(ordered)//2
    low = ordered[:half]
    high = ordered[half + len(ordered) % 2:]
    return middle(ordered), middle(low), middle(high)


def summarize(raw):
    """One row per arm from claim.csv, and the case's verdict from its arms."""
    rows = list(csv.DictReader((raw/'claim.csv').open()))
    arms = []
    for arm in dict.fromkeys(row['arm'] for row in rows):
        mine = [row for row in rows if row['arm'] == arm]
        peer = [float(row['peer_ns_per_operation']) for row in mine
                if row['peer_ns_per_operation']]
        selected = [float(row['selected_ns_per_operation']) for row in mine
                    if row['selected_ns_per_operation']]
        median, low, high = quarter(peer)
        arms.append(dict(
            arm=arm, boots=len(mine),
            machine_value=mine[0]['mmap_min_addr'],
            peer_low_ok=','.join(row['peer_low_ok'] for row in mine),
            selected_low_ok=','.join(row['selected_low_ok'] for row in mine),
            peer_uid=','.join(sorted({row['peer_uid'] for row in mine})),
            peer_ns_median='%.1f' % median,
            peer_ns_iqr='%.1f-%.1f' % (low, high),
            selected_ns_median='%.1f' % quarter(selected)[0]))
    with (raw/'arms.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(arms[0]), lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(arms)
    return arms


def application(tree, raw, arms, label=None):
    """The case's claim on the ROS 2 dataflow, one boot per arm.

    The controller manager runs under the published rule (the bound arm) or as
    the image runs it (the machine arm); everything else in the dataflow, the
    payload and the report are the existing ROS 2 case's.

    Each invocation writes its own folder, `<raw>/application/<label>/<arm>`,
    the way the realtime case gives every run its own `pilot-native`. Nothing
    is ever unlinked: an earlier run is raw data and stays where it is.
    """
    label = label or time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    from tools.eval.workloads import realtime
    applications = Path('/workspaces/store/apps/static')
    config = json.loads((HERE/'config.json').read_text())
    staged = staged_files(tree, config)
    rows = []
    for arm in arms:
        folder = raw/'application'/label/arm
        bind = None
        if ARMS[arm]['bind']:
            bind = dict(loader='/image-link',
                        plan='/candidate/image.tsv',
                        files=dict(staged, **{'image-link': LOADER}))
        # The dataflow's own settings, from its config: the vCPUs it pins and
        # the warm-up it stages. Only the manager's binding differs here.
        settings = json.loads((ROOT/'experiments/perf/realtime/config.json').read_text())
        # A rule adds a published body to one node's calls; the dataflow's own
        # 90 s deadline is kept for the machine arm and raised for the bound one
        # so a slow first start reports its log instead of being cut off.
        settings['timeout_seconds'] = 90 if not bind else 240
        # The guest boots at loglevel=3, which suppresses WARN; a later
        # argument wins, so this makes a refcount warning's stack visible.
        # WARN is KERN_WARNING, level 4, and printk drops every message with
        # `level >= console_loglevel` (kernel/printk/printk.c:1289), so the
        # console has to be at 5 or higher for that line to appear at all.
        if ARMS[arm].get('loglevel'):
            settings['kernel_args'] = 'loglevel=7'
        # The machine-value side of a debug arm is a sysctl write; the bound
        # side is the same switch folded into one process's body.
        if ARMS[arm].get('panic_on_warn') is not None:
            settings['settings'] = ('echo %d > /proc/sys/kernel/panic_on_warn\n'
                                    % ARMS[arm]['panic_on_warn'])
        metrics = realtime.collect_ros2(tree, applications, folder, 'native', settings,
                                        bind=bind)
        receipt = folder/'run'/'case1'/'publication.json.gz'
        metrics['publication'] = (json.loads(gzip.decompress(receipt.read_bytes()))
                                   if receipt.is_file() else None)
        metrics['arm'] = arm
        rows.append(metrics)
        print(json.dumps({k: metrics[k] for k in ('arm', 'statuses', 'controllers',
               'reported_joint_state_rates_hz', 'max_logged_overrun_loop_ms')}))
    (raw/'application'/label/'arms.json').write_text(json.dumps(rows, indent=2)+'\n')
    return rows


def debug(tree, raw):
    """Package the debug arm: one checked body, the image's own everything else.

    The check is compiled into the body from the unit's saved Kbuild command
    (`debug_body.py`), and the body replaces its functions in the shared IR.
    Nothing in the image, its kernel.config or another task's input moves.
    """
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare
    from tools.aot.prepare import prepare as prepare_export
    configuration = json.loads((HERE/'config.json').read_text())
    arm = configuration['debug_arm']
    checked = raw/'debug-on.bc'
    debug_body.substitute(tree, tree/'inputs/linked-ir.preopt.bc', arm['units'],
                          checked, HERE/'debug-arm.config',
                          tuple(arm['reporter'].rsplit(':', 1)))
    # The body is the checked function's own chain, the same shape the case's
    # working arm publishes: without it the proposal's closure keeps every
    # callee in the image and the object is the whole kernel.
    # `--extract-chain` keeps every definition the module holds, which for
    # this root is the whole mm subsystem (28,265 definitions, a 7.8 MB unit
    # against the case's own 8 KB). Cutting the module to what the root
    # reaches first takes it to 3,007, and the chain then inlines that.
    # `--recursive` follows calls, not a function taken as an argument: the
    # body's inlined `bsearch` passes `@cmp_map_id`, and the extraction left
    # it declared-only, so the loader refused the object ("cannot find
    # address for kernel function cmp_map_id"). Every function the root's own
    # module takes the address of is named in the same extraction.
    # Extract, then read the result: a name the kept code still uses and the
    # input defines is one the extraction dropped, and naming it in the next
    # round brings its definition along. Only functions are named - a global
    # that happens to live in .text (`C_A_D`) is refused by --func.
    defined = set(debug_body.symbols(str(checked)))
    functions = debug_body.function_names(str(checked), debug_body.text(checked))
    reachable = raw/'debug-on.reachable.bc'
    names = [arm['root']]
    for _ in range(3):
        command(raw, 'reachable', ['llvm-extract-18',
                                   *['--func=' + n for n in names],
                                   '--recursive', '--keep-const-init',
                                   checked, '-o', reachable])
        lost = [n for n in debug_body.dangling(reachable, defined, functions)
                if n not in names]
        if not lost:
            break
        names += lost
    chain = raw/'debug-on.chain.bc'
    # `--share-data` turns the body's own comparator definition into a bare
    # declaration, which the loader then refuses; without it the chain keeps
    # every definition the reachable set had (3,962 here) and still holds the
    # check.
    command(raw, 'chain', [tree/'compiler/version-object', reachable, chain, '',
                           '--inline-chain='+arm['root'], '--extract-chain'])
    checked = chain
    out = tree/'inputs/usecases/case1/debug-on'
    entries = compile_proposal(tree, None, [arm['root']], out, bitcode=checked,
                               direct_call_closure=True)
    prepare(entries, out/'package')
    (out/'package/entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    prepare_export(out/'package', out/'package/export')
    print('debug-on compiled entries:', len(entries), flush=True)


def debug_component(tree, raw, root=None, unit=None, reporter=None):
    """Only the touched unit and its debug reporter form this version."""
    from concurrent.futures import ThreadPoolExecutor
    from runtime.link.source_proposal import prepare as proposal
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    raw.mkdir(parents=True,exist_ok=True)
    configuration=json.loads((HERE/'config.json').read_text())['debug_arm']
    units=[(unit or configuration['units'][0],None)]
    saved,source=configuration['reporter'].rsplit(':',1)
    units.append((saved,ROOT/source))
    def compile_unit(item):
        index,(unit,source)=item
        if index==1 and reporter:
            return reporter
        output=raw/('debug-unit-'+str(index)+'.bc')
        result=debug_body.compile_with_check(tree,unit,output,HERE/'debug-arm.config',source)
        with (raw/('debug-unit-'+str(index)+'.log')).open('a') as stream:
            stream.write(result.stdout+result.stderr)
        result.check_returncode()
        return output
    with ThreadPoolExecutor(max_workers=2) as pool:
        bitcode=list(pool.map(compile_unit,enumerate(units)))
    linked=raw/'debug-component.bc'
    command(raw,'debug-link',['llvm-link-18',*bitcode,'-o',linked])
    debug_root(tree,raw,root or configuration['root'])


def debug_root(tree,raw,root):
    from runtime.link.source_proposal import prepare as proposal
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    linked=raw/'debug-component.bc'
    output=raw/('root-'+root)
    entries=proposal(tree,None,[root],output/'component',bitcode=linked,
        direct_call_closure=True)
    entries=[dict(entry,text_target=True) for entry in entries]
    for image in ('native','aot'):
        resolver=TargetBindings(tree/'inputs'/(image+'.vmlinux'),
            census=tree/'compiler/census-unit',ids=tree/'compiler/koperation-ids')
        bind(entries,resolver,output/image,codegen=tree/'compiler/bpf-codegen',bind_pools=True,jobs=4)
    print(json.dumps(dict(packages={image:str(output/image/'files.json') for image in ('native','aot')},
        root=root,image_build=False)))


def wine_arm(tree, raw, arm, image, disk, plan, dry_run=False):
    from importlib.util import module_from_spec, spec_from_file_location
    from tools.eval.workloads.applications import SETUP as setup
    from tools.eval.workloads.compilation import DISK_SETUP, disk_args, stage_files
    from tools.eval.workloads.realtime import execute,read
    spec=spec_from_file_location('case1_wine',HERE/'wine.py')
    workload=module_from_spec(spec);spec.loader.exec_module(workload)
    program=workload.prepare(plan)
    files=stage_files()
    files['wine-workload.py']=HERE/'wine.py'
    files['7za.exe']=Path(plan['program'])
    files['image-link']=LOADER
    files.update(staged_files(tree,json.loads((HERE/'config.json').read_text())))
    # Python is ET_EXEC at4MiB in this input. Start the controller before
    # dropping its uid; wine.guest drops uid before Wine or the peer mmap.
    command='/bin/busybox chroot /guestroot /usr/bin/python3 /wine-workload.py '
    selected=command+'selected'
    if ARMS[arm]['bind']=='process':
        selected='/bin/busybox sh -c '+__import__('shlex').quote(
            'exec /image-link --result /output/publication.json --process-tree $$ /candidate/image.tsv -- '+selected)
    setting=str(plan['machine_mmap_min_addr'])
    script=setup+DISK_SETUP+'''bb=/bin/busybox
$bb mkdir -p /output/wine
$bb chmod 1777 /output/wine
$bb mount --bind /output /guestroot/output
$bb cp /wine-workload.py /guestroot/wine-workload.py
$bb cp /7za.exe /guestroot/7za.exe
$bb chmod 1777 /guestroot/tmp
echo 4096 > /proc/sys/vm/mmap_min_addr
set +e
'''+command+'''seed > /output/seed.stdout 2> /output/seed.stderr
echo $? > /output/seed.rc
'''+f'echo {setting} > /proc/sys/vm/mmap_min_addr\n'+'''$bb cat /proc/sys/vm/mmap_min_addr > /output/mmap-min-addr
echo CASE_REALTIME_START > /dev/console
'''+command+'peer --address '+str(plan['peer_address'])+''' > /output/peer.stdout 2> /output/peer.stderr &
peer_pid=$!
while [ ! -f /output/wine/peer.ready ]; do $bb sleep 0.01; done
'''+selected+''' > /output/selected.stdout 2> /output/selected.stderr
echo $? > /output/selected.rc
wait "$peer_pid"
echo $? > /output/peer.rc
$bb cat /proc/sys/vm/mmap_min_addr > /output/mmap-min-addr-after
$bb dmesg > /output/dmesg
echo CASE_REALTIME_END > /dev/console
echo done > /output/done
'''
    subprocess.run(['sh','-n'],input=script,text=True,check=True)
    for path in (*files.values(),disk):path.stat()
    if dry_run:
        return dict(arm=arm,program=program,machine_mmap_min_addr=plan['machine_mmap_min_addr'],
            peer_address=plan['peer_address'],shell_parsed=1,staged_files=len(files),
            image=image,cpus=4,guest_memory_mib=2048,guest_boots=0,image_build=False)
    raw.mkdir(parents=True,exist_ok=False)
    execute(tree,raw,image,dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,
        extra_qemu_args=disk_args(disk)),60,files,script,timeout_seconds=600)
    def retained(name):
        path=raw/'run'/(name+'.gz')
        return read(raw/'run',name) if path.exists() else ''
    results={}
    for name in ('seed','peer','selected'):
        text=retained('wine/'+name+'.json')
        results[name]=json.loads(text) if text else {}
    text=retained('publication.json')
    publication=json.loads(text) if text else {}
    results['publication']=publication
    (raw/'wine-results.json').write_text(json.dumps(results,indent=2)+'\n')
    selected=results['selected'];peer=results['peer'];seed=results['seed']
    row=dict(arm=arm,boot=raw.name,raw=str(raw),
        machine_mmap_min_addr=retained('mmap-min-addr').strip(),
        machine_mmap_min_addr_after=retained('mmap-min-addr-after').strip(),
        seed_rc=seed.get('returncode'),seed_server_wait_rc=seed.get('server_wait_returncode'),
        program_exit_status=selected.get('program_exit_status'),output_check=selected.get('output_check'),
        selected_rc=retained('selected.rc').strip(),input_bytes=selected.get('input_bytes'),
        peer_requested_address=peer.get('requested_address'),peer_mapped=peer.get('mapped'),
        peer_errno=peer.get('errno'),peer_uid=peer.get('uid'),
        peer_started_ns=peer.get('started_ns'),peer_finished_ns=peer.get('finished_ns'),
        selected_started_ns=selected.get('started_ns'),selected_finished_ns=selected.get('finished_ns'),
        publication_rc=publication.get('returncode'),
        linked_entries=publication.get('linked_entries',0 if ARMS[arm]['bind'] is None else None),
        restored_entries=publication.get('restored_entries',0 if ARMS[arm]['bind'] is None else None),
        tiers=json.dumps(publication.get('loaded_programs',{})))
    for index,operation in enumerate(selected.get('operations',[])):
        row['operation_'+str(index)+'_rc']=operation['returncode']
        row['operation_'+str(index)+'_output_check']=operation['output_check']
        row['operation_'+str(index)+'_stdout_bytes']=operation['stdout_bytes']
        row['operation_'+str(index)+'_stderr_bytes']=operation['stderr_bytes']
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--boots', type=int, default=1)
    parser.add_argument('--image', choices=('native', 'aot'), default='native')
    parser.add_argument('--wine-data-disk',type=Path)
    parser.add_argument('--wine-config',type=Path)
    parser.add_argument('--debug-root',default='shmem_file_read_iter')
    parser.add_argument('--debug-unit')
    parser.add_argument('--debug-reporter',type=Path)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--workload-binary', type=Path,
                        help='reuse the retained userspace workload without compiling')
    parser.add_argument('--arms', default='machine-off,process-on')
    parser.add_argument('--label', help='the run folder; default is the UTC time')
    parser.add_argument('phase', nargs='?', default='run',
                        choices=('codegen', 'run', 'summarize', 'application',
                                 'debug','debug-component','debug-root','wine'))
    args = parser.parse_args()
    tree, raw = args.tree.resolve(), args.raw.resolve()
    arms = args.arms.split(',')
    if args.dry_run and args.phase == 'wine':
        plan=json.loads(args.wine_config.read_text())
        for arm in arms:
            print(json.dumps(wine_arm(tree,raw/arm,arm,args.image,args.wine_data_disk,plan,True)))
        return
    if args.dry_run:
        print(json.dumps(dict(phase=args.phase,arms=arms,image=args.image,image_build=False,
            component_compile=args.phase=='debug-component',data_disk=str(args.wine_data_disk))))
        return
    raw.mkdir(parents=True, exist_ok=True)
    if args.phase == 'wine':
        plan=json.loads(args.wine_config.read_text());rows=[]
        for arm in arms:
            for boot in range(args.boots):
                folder=raw/arm/('boot-%02d'%boot)
                try:
                    row=wine_arm(tree,folder,arm,args.image,args.wine_data_disk,plan)
                except Exception as error:
                    row=dict(arm=arm,boot=folder.name,raw=str(folder),
                        exception_type=type(error).__name__,exception_text=str(error))
                rows.append(row);print(json.dumps(row),flush=True)
                fields=list(dict.fromkeys(key for item in rows for key in item))
                with (raw/'results.csv').open('w',newline='') as stream:
                    writer=csv.DictWriter(stream,fields,lineterminator=chr(10));writer.writeheader();writer.writerows(rows)
        return
    if args.phase == 'debug-root':
        debug_root(tree,raw,args.debug_root)
        return
    if args.phase == 'codegen':
        codegen(tree, raw, arms)
        return
    if args.phase == 'debug-component':
        debug_component(tree,raw,args.debug_root,args.debug_unit,args.debug_reporter)
        return
    if args.phase == 'debug':
        debug(tree, raw)
        return
    if args.phase == 'application':
        application(tree, raw, arms, args.label)
        return
    if args.phase == 'summarize':
        for arm in summarize(raw):
            print(json.dumps(arm), flush=True)
        return
    rows = [row for arm in arms for row in run_arm(
        tree, raw, arm, args.boots, args.image, args.workload_binary)]
    for row in rows:
        print(json.dumps(row), flush=True)
    # Arms are run in batches (a boot takes minutes), so a batch replaces its
    # own arms' rows and keeps every other arm's. A workload that prints a
    # different row kind adds columns, and the schema is the union.
    keep = []
    if (raw/'claim.csv').exists():
        keep = [row for row in csv.DictReader((raw/'claim.csv').open())
                if row['arm'] not in set(arms)]
    merged = keep + rows
    fields = list(dict.fromkeys(key for row in merged for key in row))
    with (raw/'claim.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(merged)


if __name__ == '__main__':
    main()
