"""Case study 1: a whole-machine configuration bound to one process.

The case (docs/case-studies.md §1) is that a configuration Linux can only hold
machine-wide is bound to one process, while every other process keeps the
machine's own value. This runner reuses, and does not reimplement:

- codegen: `experiments/usecases/uc1-specialized/codegen/e2-whole-chain/source.py`
  with this directory's `config.json`, whose `assumption` names a scalar
  global (`init_on_alloc`) and the value to freeze into the body;
- binding: `runtime/link/image_link.c` `--process-tree PID` and `--cgroup`,
  which publish a rule the kernel evaluates per call
  (`kernel/ebpfos/kernel_rule.c` `ebpfos_rule_resolve`);
- boot: `tools.kvm_guest.guest`; arms run one boot each unless `--boots`.

    python3 experiments/case1-per-process-config/runner.py --tree <tree> \\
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

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCE = ROOT/'experiments/usecases/uc1-specialized/codegen/e2-whole-chain/source.py'
sys.path.insert(0, str(ROOT))

# Allocate, dirty, free, allocate again, and record what the allocator gave
# back before this worker wrote it. Under init_on_alloc the fresh page is
# zeroed; under the machine value it may still hold the earlier bytes.
WORKLOAD = r'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define PAGES 256
#define ROUNDS 20000
#define PAGE 4096
static inline uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
 return (uint64_t)t.tv_sec*1000000000ull+(uint64_t)t.tv_nsec;}
int main(int argc,char **argv){
 const char *name = argc>1?argv[1]:"worker";
 char *set = calloc(PAGES, PAGE);
 if (!set) return 2;
 uint64_t zero=0, dirty=0, start=now();
 for (int round=0; round<ROUNDS; ++round) {
  char *page = malloc(PAGE);
  if (!page) return 3;
  memset(set+(round%PAGES)*PAGE, (char)(round|1), PAGE);
  free(page);
  char *again = malloc(PAGE);
  if (!again) return 4;
  if (again[0] == 0) zero++; else dirty++;
  again[0] = (char)round;
  free(again);
 }
 uint64_t elapsed = now()-start;
 printf("worker,%s,%llu,%llu,%llu,%llu\n", name,
  (unsigned long long)ROUNDS, (unsigned long long)zero,
  (unsigned long long)dirty, (unsigned long long)elapsed);
 free(set);
 return 0;
}
'''

# Each arm: what the image holds, and what a rule binds.
ARMS = {
    'machine-off': dict(bind=None),      # the image's own value, as Linux gives it
    'machine-on': dict(bind=None),       # the other machine-wide value, for the controls
    'process-on': dict(bind='process'),  # the image's value, with the bound body on one tree
    'process-on-cgroup': dict(bind='cgroup'),
}

SETUP = '\n'.join([
    '/bin/busybox ln -s busybox /bin/sh',
    '/bin/busybox mkdir -p /tmp /sys/fs/cgroup',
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


def workload(raw):
    raw.mkdir(parents=True, exist_ok=True)
    source, binary = raw/'workload.c', raw/'workload'
    source.write_text(WORKLOAD)
    command(raw, 'workload-build', ['clang-18', '-static', '-O2', source, '-o', binary])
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
    peer = '/workload peer > /output/peer.csv 2> /output/peer.stderr\n'
    if not bind:
        selected = ('/workload selected > /output/selected.csv '
                    '2> /output/selected.stderr\necho $? > /output/selected.rc\n')
    elif bind == 'process':
        selected = ('/bin/busybox sh -c \'echo $$ > /output/selected.pid; '
                    'exec /image-link --result /output/publication.json '
                    '--process-tree $$ /candidate/image.tsv -- /workload selected\' '
                    '> /output/selected.csv 2> /output/selected.stderr\n'
                    'echo $? > /output/selected.rc\n')
    else:
        selected = ('/image-link --result /output/publication.json '
                    '--cgroup /sys/fs/cgroup/selected /candidate/image.tsv '
                    '-- /workload selected > /output/selected.csv '
                    '2> /output/selected.stderr\necho $? > /output/selected.rc\n')
    return SETUP + peer + selected + '/bin/busybox dmesg > /output/dmesg\nexit 0\n'


def read_worker(folder, worker):
    """One worker's row, or the exact reason it has none."""
    path = folder/(worker+'.csv.gz')
    if not path.is_file():
        return dict(status='missing', operations='', observed_zero='',
                    dirty_at_start='', elapsed_ns='', ns_per_operation='')
    text = gzip.decompress(path.read_bytes()).decode()
    rows = [row for row in csv.reader(text.splitlines())
            if row and row[0] == 'worker' and row[1] == worker]
    if not rows:
        return dict(status='no-row', operations='', observed_zero='',
                    dirty_at_start='', elapsed_ns='', ns_per_operation='')
    _, _, operations, zero, dirty, elapsed = rows[0][:6]
    return dict(status='ok', operations=operations, observed_zero=zero,
                dirty_at_start=dirty, elapsed_ns=elapsed,
                ns_per_operation='%.1f' % (int(elapsed)/max(int(operations), 1)))


def read_boot(folder):
    run = folder/'run'/'case1'
    row = dict(arm=folder.parent.name, boot=folder.name)
    for name in ('publication.json', 'publication.rc', 'selected.rc'):
        path = run/(name+'.gz')
        row[name.replace('.', '_')] = (gzip.decompress(path.read_bytes()).decode().strip()
                                       if path.is_file() else '')
    for worker in ('peer', 'selected'):
        worker_row = read_worker(run, worker)
        row[worker+'_status'] = worker_row.pop('status')
        row.update({worker+'_'+key: value for key, value in worker_row.items()})
    return row


def run_arm(tree, raw, arm, boots):
    from tools.kvm_guest import guest
    config = json.loads((HERE/'config.json').read_text())
    binary = workload(raw/'workload')
    script = launch(arm)
    rows = []
    for index in range(boots):
        folder = raw/arm/('boot-%02d' % index)
        folder.mkdir(parents=True, exist_ok=True)
        (folder/'launch.sh').write_text(script)
        files = {'workload': binary,
                 'image-link': tree/'toolchain/llvm-bpf/bin/image-link'}
        package = (tree/'inputs/usecases/case1'/config['bound_arm']
                   /'package/export')
        for path in package.parent.iterdir():
            if path.is_file():
                files['candidate/'+path.name] = path.resolve()
        guest(folder, folder/'run', tree/'inputs/native.bzImage', files, script,
              'case1', kernel_args='pti=off', retire_staging=True,
              staging_root=Path('/var/tmp/case1-staging')/arm/('boot-%02d' % index))
        rows.append(read_boot(folder))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--boots', type=int, default=1)
    parser.add_argument('--arms', default='machine-off,process-on')
    parser.add_argument('phase', nargs='?', default='run', choices=('codegen', 'run'))
    args = parser.parse_args()
    tree, raw = args.tree.resolve(), args.raw.resolve()
    arms = args.arms.split(',')
    raw.mkdir(parents=True, exist_ok=True)
    if args.phase == 'codegen':
        codegen(tree, raw, arms)
        return
    rows = [row for arm in arms for row in run_arm(tree, raw, arm, args.boots)]
    for row in rows:
        print(json.dumps(row), flush=True)
    with (raw/'claim.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()