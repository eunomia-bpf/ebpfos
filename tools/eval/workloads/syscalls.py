"""Per-syscall cost on Native and the compiled image, one boot per image.

Runs `syscall-bench` (experiments/perf/attribution/syscall-bench.c) once per
mode inside each image's own guest, with the same binary and the same
iteration counts, and records one ratio per alternating boot pair. The paired
median and full range summarize those ratios; arm medians and their ratio are
also retained.
Raw cycle outputs can be summarized again with --summarize-only.

One boot per image rather than one per mode: the modes do not interact, and a
boot costs a minute while a mode costs seconds. Both images boot the same
kernel configuration with the same RAM, CPU count and pinned vCPUs.

usage (heavy group, one job):
  python3 tools/eval/workloads/syscalls.py --tree T --run NAME
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.kvm_guest.memory import pin_vcpus  # noqa: E402
from tools.eval.workloads.attribution import record_inputs  # noqa: E402
from runtime.measure.host_contention import observe_host, contention_metrics  # noqa: E402
from tools.common import write_csv_stream

HERE = ROOT/'experiments/perf/attribution'


def workload_files(tree, *, prepared=False):
    """Use one shared set of userspace helpers for pairs and mapped profiles."""
    if not prepared:
        subprocess.run(['make', 'MAKEFILES=', '-f', str(HERE/'perf.mk'), 'T='+str(tree),
                        'JOBS='+str(os.environ.get('JOBS', os.cpu_count() or 1)),
                        'perf-workload-tools'], cwd=ROOT, check=True)
    output = tree/'inputs/workloads'
    return output/'syscall-bench', output/'bench-body', output/'kv-server'

# Iterations per mode: enough that one call is a small part of the whole, few
# enough that a mode finishes in seconds under the guest's 4 vCPUs.
# One application workload: the key-value server answers 20,000 requests over a
# UNIX socket, every fourth one going through the page cache.
APPS = {'kv': 20000}
# The project's own low-level workload, in its application shapes: a write
# loop, a stat loop and a fault loop over a file. Static, so the guest can run
# them, and each is one number per boot.
LOW_LEVEL = {'file-write': 20000, 'file-stat': 20000, 'file-fault': 20000}
# fio is a genuine application-level I/O benchmark, and the guest cannot run
# it: the workload set's copy is a PIE needing /lib64/ld-linux-x86-64.so.2 and
# its shared libraries, which the minimal initramfs does not carry, so the
# shell reports "/fio: not found" and the loader is what is missing (measured
# 2026-11-12). It stays as an option for a guest that stages the loader.
FIO_JOB = '''[global]
ioengine=psync
rw=randread
bs=4k
size=8m
iodepth=1
direct=0
time_based=0
runtime=2
[read]
filename=/tmp/fio-file
'''
USE_FIO = False
# Each application workload runs KV_REPEATS times per boot; the first warms
# the page cache, so the median is taken over all of them and the spread is
# reported rather than hidden.
KV_REPEATS = 5
FIO_REPEATS = 3
MODES = {
    'getpid': 200000,
    'mmap': 20000,
    'exec': 2000,
    'read': 100000,
    'write': 200000,
    'pipe': 50000,
    'socket': 50000,
}
LAUNCH = '''exec 2>/output/controller.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp /data
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox dd if=/dev/zero of=/tmp/payload bs=64k count=1 2> /dev/null
/bin/busybox cat /proc/stat > /output/contention-start.stat
echo PERF_SYSCALL_START > /dev/console
{loops}
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo PERF_SYSCALL_END > /dev/console
echo done > /output/done
/bin/busybox dmesg > /output/dmesg
'''


def paired_tables(rows):
    """Pair within a cycle before taking medians; keep every observed pair."""
    cycles = {}
    for row in rows:
        cycles.setdefault(row['cycle'], {})[row['image']] = row
    paired = []
    for cycle, arms in sorted(cycles.items()):
        native, aot = arms['native'], arms['aot']
        for mode in native.keys() - {'cycle', 'image'}:
            paired.append(dict(cycle=cycle,
                               order='native-aot' if cycle % 2 == 0 else 'aot-native',
                               mode=mode, native=native[mode], aot=aot[mode],
                               ratio=aot[mode]/native[mode]))
    paired.sort(key=lambda row: (row['cycle'], row['mode']))
    summary = []
    for mode in sorted({row['mode'] for row in paired}):
        samples = [row for row in paired if row['mode'] == mode]
        native = statistics.median(row['native'] for row in samples)
        aot = statistics.median(row['aot'] for row in samples)
        ratios = [row['ratio'] for row in samples]
        summary.append(dict(mode=mode, unit='iops' if mode == 'fio' else 'ns',
                            pairs=len(samples), native_median=native, aot_median=aot,
                            ratio_median=statistics.median(ratios),
                            ratio_min=min(ratios), ratio_max=max(ratios),
                            ratio_of_medians=aot/native))
    return paired, summary


def write_paired(raw, rows):
    import gzip
    paired, summary = paired_tables(rows)
    for row in paired:
        results, exits = {}, {}
        for image in ('native', 'aot'):
            folder = raw/f"cycle{row['cycle']}"/image/image
            names = ([f'kv-{repeat}.csv' for repeat in range(KV_REPEATS)]
                     if row['mode'] == 'kv' else [row['mode']+'.csv'])
            try:
                results[image] = [gzip.decompress((folder/(name+'.gz')).read_bytes())
                    .decode().strip().split(',')[:3 if row['mode'] in LOW_LEVEL else 2]
                    for name in names]
                exits[image] = int(gzip.decompress((folder/'launch.rc.gz').read_bytes()))
            except OSError:
                results[image], exits[image] = None, None
            row[image+'_result'] = json.dumps(results[image])
            row[image+'_launch_rc'] = exits[image]
        row['matched'] = (int(results['native'] == results['aot'] and all(code == 0 for code in exits.values()))
                          if all(value is not None for value in results.values()) else None)
    for row in summary:
        row['matched_pairs'] = sum(item['matched'] == 1 for item in paired if item['mode'] == row['mode'])
    for name, records in (('paired.csv', paired), ('paired-summary.csv', summary)):
        with (raw/name).open('w', newline='') as stream:
            write_csv_stream(stream, records, list(records[0]))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--cpus', default='0-3')
    parser.add_argument('--pin-vcpus', action='store_true',
                        help='bind each guest vCPU to one host CPU in the selected set')
    parser.add_argument('--cycles', type=int, default=1,
                        help='repeat the whole Native/compiled pair and take the median per mode; '
                             'alternates the order so host drift hits both arms')
    parser.add_argument('--summarize-only', action='store_true',
                        help='read retained cycle outputs without compiling or booting')
    parser.add_argument('--package', type=Path,
                        help='package (files.json) built for the aot image, published globally before the aot arm runs')
    parser.add_argument('--prepared-tools', action='store_true',
                        help='consume existing shared helpers without invoking their build')
    args = parser.parse_args()
    # Pin this process, which QEMU inherits: both arms then share one CPU set.
    subprocess.run(['taskset', '-cp', args.cpus, str(__import__('os').getpid())], check=True,
                   stdout=subprocess.DEVNULL)
    tree = args.tree.resolve()
    raw = tree/'raw/attribution'/args.run
    raw.mkdir(parents=True, exist_ok=True)
    if not args.summarize_only:
        bench, body, kv = workload_files(tree, prepared=args.prepared_tools)
        (raw/'fio.job').write_text(FIO_JOB)
        # The read mode needs a file that exists in this guest; every mode gets the
        # same environment so a missing variable can never be the difference.
        loops = '\n'.join('BENCH_FILE=/tmp/payload /syscall-bench %s %d > /output/%s.csv'
                          % (mode, count, mode) for mode, count in MODES.items())
        loops += '\n' + '\n'.join('/kv-server /tmp/kv.sock %d /tmp/payload > /output/kv-%d.csv'
                                   % (count, repeat)
                                   for count in APPS.values() for repeat in range(KV_REPEATS))
        # fio: three runs, each writing its own report; the driver reads the
        # reported iops so the two images are compared on the workload's own
        # measure rather than on wall clock.
        loops += '\n' + '\n'.join('/low-level %s > /output/%s.csv' % (mode, mode)
                                   for mode in LOW_LEVEL)
        if USE_FIO:
            loops += '\n/bin/busybox dd if=/dev/zero of=/tmp/fio-file bs=64k count=128 2> /dev/null'
            loops += '\n' + '\n'.join('/fio /fio.job --output-format=json --output=/output/fio-%d.json'
                                       % repeat for repeat in range(FIO_REPEATS))
        launch = LAUNCH.format(loops=loops)
        subprocess.run(['bash', '-n'], input=launch, text=True, check=True)
    if not args.summarize_only:
        record_inputs(tree, raw, args.cpus, extra=(Path(__file__), HERE/'syscall-bench.c',
                      HERE/'kv-server.c', HERE/'body.c', bench, kv, body, tree/'inputs/workloads/low-level'))
    rows = []
    import gzip
    # A pair repeats with the order reversed, so a drift of the host lands on
    # both arms. Each cycle keeps its own folder; the table is the median.
    cycles = (sorted(int(p.name[5:]) for p in raw.glob('cycle*')
                     if p.is_dir() and p.name[5:].isdigit())
              if args.summarize_only else range(args.cycles))
    for cycle in cycles:
      order = ('native', 'aot') if cycle % 2 == 0 else ('aot', 'native')
      for image in order:
          out = raw/(f'cycle{cycle}')/image
          out.mkdir(parents=True, exist_ok=True)
          # guest() builds QEMU's argv itself and QEMU inherits this process's
          # affinity, so the whole driver runs pinned and both arms share one CPU
          # set without a wrapper.
          if not args.summarize_only:
              record_inputs(tree, out, args.cpus, extra=(Path(__file__), bench, kv, body))
              with tempfile.TemporaryDirectory(prefix='perf-pinning-', dir='/var/tmp') as control:
                  qmp = Path(control)/'qmp.sock'
                  pinned = []
                  started, stop = threading.Event(), threading.Event()
                  serial = bytearray()
                  def pin(process, data):
                      if args.pin_vcpus and not pinned:
                          pinned.extend(pin_vcpus(qmp, sorted(os.sched_getaffinity(0))))
                          (out/'pinning.json').write_text(json.dumps(pinned, indent=2)+'\n')
                      serial.extend(data)
                      if b'PERF_SYSCALL_START' in serial:
                          started.set()
                      if b'PERF_SYSCALL_END' in serial:
                          stop.set()
                      del serial[:-256]
                  placement = dict(on_serial=pin)
                  if args.pin_vcpus:
                      placement['extra_qemu_args'] = ('-qmp', f'unix:{qmp},server=on,wait=off')
                  observer = threading.Thread(target=observe_host, args=(out, pinned, started, stop))
                  observer.start()
                  try:
                      arm_files = {'syscall-bench': bench, 'bench-body': body, 'kv-server': kv,
                                   'low-level': tree/'inputs/workloads/low-level'}
                      if USE_FIO:
                          arm_files.update({'fio': tree/'inputs/workloads/e4/fio', 'fio.job': raw/'fio.job'})
                      arm_launch = launch
                      if args.package and image == 'aot':
                          from tools.eval.workloads.applications import PACKAGE_LAUNCH, package_files
                          arm_files.update(package_files(args.package.resolve(), out, launch))
                          arm_launch = PACKAGE_LAUNCH
                      guest(out, out, tree/'inputs'/('native.bzImage' if image == 'native' else 'aot.bzImage'),
                            arm_files, arm_launch, image,
                            memory_mib=2048, staging_root=raw/'staging', **placement)
                  finally:
                      stop.set()
                      observer.join()
                  (out/'contention.json').write_text(json.dumps(
                      contention_metrics(out, run=out/image), indent=2)+'\n')
          measured = {}
          if USE_FIO:
              fio = []
              for repeat in range(FIO_REPEATS):
                  packed = out/image/('fio-%d.json.gz' % repeat)
                  if not packed.is_file():
                      raise SystemExit('missing %s: fio did not finish' % packed)
                  report = json.loads(gzip.decompress(packed.read_bytes()))
                  fio.append(report['jobs'][0]['read']['iops'])
              measured['fio'] = statistics.median(fio)
              print('%s fio %d runs: median %.0f iops, range %.0f-%.0f'
                    % (image, len(fio), measured['fio'], min(fio), max(fio)), flush=True)
          # low-level prints one CSV row per case: case,checks,value,elapsed_ns,...
          for mode in LOW_LEVEL:
              packed = out/image/(mode+'.csv.gz')
              if not packed.is_file():
                  raise SystemExit('missing %s: the guest did not finish %s' % (packed, mode))
              row = gzip.decompress(packed.read_bytes()).decode().splitlines()[0].split(',')
              measured[mode] = float(row[3])/max(1, int(row[1]))
          for mode in list(MODES) + list(APPS):
              # guest(out, out, ...) writes the run under out/<label>/, and the
              # label is the image name, so its /output sits at out/<image>/.
              if mode in APPS:
                  samples = []
                  for repeat in range(KV_REPEATS):
                      packed = out/image/('%s-%d.csv.gz' % (mode, repeat))
                      _, count, elapsed = gzip.decompress(packed.read_bytes()).decode().strip().split(',')
                      samples.append(int(elapsed)/int(count))
                  measured[mode] = statistics.median(samples)
                  spread = (min(samples), max(samples))
                  print('%s %s %d runs: median %.0f ns, range %.0f-%.0f'
                        % (image, mode, len(samples), measured[mode], *spread), flush=True)
                  continue
              packed = out/image/(mode+'.csv.gz')
              if not packed.is_file():
                  raise SystemExit('missing %s: the guest did not finish %s' % (packed, mode))
              # "mode,iterations,nanoseconds"
              _, count, elapsed = gzip.decompress(packed.read_bytes()).decode().strip().split(',')
              measured[mode] = int(elapsed)/int(count)
          rows.append(dict(cycle=cycle, image=image, **{mode: measured[mode]
                                            for mode in list(MODES) + list(APPS) + list(LOW_LEVEL)
                                            + (['fio'] if USE_FIO else [])}))
          print(json.dumps(rows[-1]), flush=True)
      # A later boot may fail: retain every completed pair immediately.
      summary = write_paired(raw, rows)
    # Median per mode over the cycles, and the ratio of those medians.
    table = []
    for mode in list(MODES) + list(APPS) + list(LOW_LEVEL) + (['fio'] if USE_FIO else []):
        native = statistics.median(row[mode] for row in rows if row['image'] == 'native')
        aot = statistics.median(row[mode] for row in rows if row['image'] == 'aot')
        ratios = [row[mode] for row in rows if row['image'] == 'aot']
        table.append(dict(mode=mode, native_ns=round(native, 1), aot_ns=round(aot, 1),
                          ratio=round(aot/native, 4) if native else None,
                          cycles=len(ratios)))
    # Historical arm-median summaries stay intact when retained raw data is read.
    if not args.summarize_only:
      with (raw/'syscalls.csv').open('w', newline='') as stream:
          write_csv_stream(stream, table, ['mode', 'native_ns', 'aot_ns', 'ratio', 'cycles'], lineterminator='\r\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
