"""Q1: a real upstream fix published live to one container, then to all.

The case study as the coordinator's list states it (docs/implementation.md,
"Q1, a real fix deployed live per container"): an nginx container serves static
files under wrk; mid-run a real upstream Linux fix after 7.1.8, in a function on
nginx's path, is published to that one container while the workload runs, and
then to the second container. The claim is zero failed requests across both
switches, with the p99 of each stage and each switch's own time.

The version is experiments/usecases/component-composition/agent-variants/
__filemap_add_folio.c: this tree's own __filemap_add_folio with the one
statement of upstream 86da3f7e1e (mm/filemap: __filemap_add_folio() restore
index before retrying). servefile and mmap both reach it through
filemap_fault -> __filemap_get_folio -> filemap_add_folio, and the function is
a compiled body in this image.

Why a container at all: the publication is scoped by cgroup, which is this
kernel's own way of naming "this application". Two nginx containers, each in
its own cgroup, is exactly the per-container scope, and the second one is the
control that must keep the image's own body while the first runs the fix.

Nothing here is a new mechanism: the publication is /image-link --cgroup from
the composition runtime, the same command and the same plan format
experiments/usecases/component-composition/scoped.py uses. What differs is the
workload: a real server under a real load generator, and a stage layout that
answers a deployment question (did any request fail, what did the switch cost).

usage (queue: python3 -m tools.jobs submit --kvm --lane CORE -- ...):
  q1_nginx.py --tree T --out DIR --applications /workspaces/store/apps/static
      --pair PAIR.json [--cpu host,pcid=off,la57=off] [--seconds 90]
      [--switch-after 30] [--all-after 60]
"""
import argparse
import gzip
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

# The controller. nginx and wrk come from the shared static base; each nginx
# gets its own cgroup, its own document root on the disk and its own log.
# wrk starts at once and runs for the whole window, so a stage boundary is a
# publication and not a restart: if a switch drops a connection, wrk reports it
# as a failed request rather than the run starting over.
LAUNCH = r'''exec 2> /output/controller.stderr
set -eu
bb=/bin/busybox
say() { $bb printf 'Q1 %s\n' "$1" > /dev/ttyS0 2>/dev/null || :; }
$bb ln -s busybox /bin/sh || :
$bb stty -F /dev/ttyS0 raw -echo || :
$bb mkdir -p /data /sys/fs/cgroup /output /var/log/nginx /var/lib/nginx /tmp
$bb mount -t tmpfs none /tmp
$bb losetup /dev/loop0 /disk.img
$bb mount -t ext4 /dev/loop0 /data
say disk-mounted
$bb ifconfig lo 127.0.0.1 up
if $bb mount -t cgroup2 none /sys/fs/cgroup 2> /output/cgroup.stderr; then
 echo 0 > /output/cgroup.rc
else
 echo 1 > /output/cgroup.rc
fi
say cgroup-$($bb cat /output/cgroup.rc)
$bb mkdir -p /sys/fs/cgroup/one /sys/fs/cgroup/two
# nginx resolves its `user` directive through getpwnam, and this guest root is
# a cpio with no /etc at all, so even `user root` fails with
# `getpwnam("root") failed` and it exits before listening. The shared static
# base writes these two lines for the same reason (perf attribution
# applications.py:39-41); write the same two files here.
$bb mkdir -p /etc
[ -f /etc/passwd ] || echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd
[ -f /etc/group ] || echo 'root:x:0:' > /etc/group
say passwd-written
# Static content: one 64 KiB file per round, so every served request either
# hits the page cache or misses it deterministically.
for side in one two; do
 $bb mkdir -p /data/$side
 i=0
 while [ $i -lt 64 ]; do $bb dd if=/dev/zero of=/data/$side/f$i bs=64k count=1 2>/dev/null; i=$((i+1)); done
done
# Each nginx in its own cgroup, its own root, its own port.
for side in one two; do
 case $side in one) port=8081;; two) port=8082;; esac
 $bb mkdir -p /data/$side/conf /data/$side/root /data/$side/logs
 cp /data/$side/f* /data/$side/root/ 2>/dev/null || :
 # This config is the shape the shared static base proved (perf attribution's
 # nginx stage), for two reasons measured here: the guest root is a cpio with
 # no /etc/passwd, so nginx's default user "nobody" fails lookup and it exits
 # with `getpwnam("nobody") failed` before listening; and the http block needs
 # no mime.types, which the cpio does not carry either.
 $bb cat > /data/$side/conf/nginx.conf <<CONF
user root;
worker_processes 2;
pid /data/$side/logs/nginx.pid;
error_log /data/$side/logs/error.log warn;
events { worker_connections 1024; }
http {
 access_log off;
 sendfile on;
 tcp_nopush on;
 server {
  listen $port;
  location / { root /data/$side/root; }
 }
}
CONF
 $bb sh /start.sh /sys/fs/cgroup/$side /nginx -c /data/$side/conf/nginx.conf -p /data/$side
 echo $port > /data/$side/port
done
say nginx-started
# Wait for both listeners before loading them: a connection refused at the
# start of the window would be counted as a failed request caused by nothing.
for side in one two; do
 port=$($bb cat /data/$side/port)
 attempt=0
 while [ $attempt -lt 200 ]; do
  if $bb nc -z 127.0.0.1 "$port" 2>/dev/null; then break; fi
  $bb usleep 100000
  attempt=$((attempt + 1))
 done
 echo "$side-ready-$($bb cat /output/ready-$side.ticks 2>/dev/null || echo $attempt)" > /output/ready-$side
done
say listeners-ready
$bb cat /proc/kallsyms > /output/kallsyms
$bb uname -a > /output/uname
'''

# Put a process in its cgroup, then become it: the container's own scope. The
# whole point of Q1 is that the publication is scoped to this cgroup, so the
# process must be in the group before it starts serving, not moved afterwards.
START = r'''#!/bin/busybox sh
# usage: start.sh CGROUP COMMAND ARGS...
bb=/bin/busybox
group=$1
shift
echo $$ > "$group/cgroup.procs" || :
exec "$@"
'''

# One wrk per container, started together and left running to the end of the
# window. --latency is what makes wrk record the percentiles, and its summary
# carries the request count, the non-2xx count and the socket errors, which is
# where a failed request across a switch appears.
LOAD = r'''for side in one two; do
 port=$($bb cat /data/$side/port)
 ( wrk --latency -t2 -c32 -d@SECONDS@s "http://127.0.0.1:$port/f0" > /output/wrk-$side.txt 2>&1 ) &
done
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--applications', type=Path,
                        default=Path('/workspaces/store/apps/static'))
    parser.add_argument('--pair', type=Path, default=None)
    parser.add_argument('--package', type=Path, default=None,
                        help='publish this prepared package as the changed side '
                             'instead of a pair\'s candidate; for a controlled '
                             'comparison against a package known to load')
    parser.add_argument('--run', default=None)
    parser.add_argument('--cpu', default='host')
    parser.add_argument('--seconds', type=int, default=90,
                        help='the whole wrk window; both switches fall inside it')
    parser.add_argument('--switch-one', type=int, default=30,
                        help='seconds into the window for the first container')
    parser.add_argument('--switch-all', type=int, default=60,
                        help='seconds into the window for the second container')
    parser.add_argument('--image-link', type=Path, default=None,
                        help='loader to publish with (default: the one shared '
                             'build from tools.toolchain.image-link())')
    parser.add_argument('--memory', type=int, default=2048)
    parser.add_argument('--disk', default=None,
                        help='the ext4 disk the document roots live on '
                             '(default: the composition runtime\'s own)')
    args = parser.parse_args()
    tree = args.tree.resolve()
    out = (tree/'raw/usecases'/(args.run or 'q1-nginx-'+time.strftime('%Y%m%d-%H%M%S')))
    out.mkdir(parents=True, exist_ok=True)
    if args.package:
        # One package, published twice: the controlled comparison against a
        # package that is known to load. The image side is not published here,
        # so it is the same directory; what changes between the two stages is
        # only which container the same plan reaches.
        plans = {'image': args.package.resolve(), 'changed': args.package.resolve()}
    else:
        if not args.pair:
            raise SystemExit('give --pair or --package')
        pair = json.loads(args.pair.read_text())
        components = pair.get('components') or [pair]
        if len(components) != 1:
            raise SystemExit('Q1 publishes one fix; the pair holds %d components' % len(components))
        component = components[0]
        image_version, changed = component['versions'][0], component['versions'][1]
    # The package a publication loads is the prepared directory its plan sits in:
    # image.tsv names object-0.o beside it, and image-link resolves a plan's
    # relative object names in the plan's own directory. versions.json names
    # files.json inside the package, while four_family's pair names the package
    # itself, so both shapes are resolved here (the same trap four_family.py
    # records). A files.json that names the plan is the package.
    def prepared(version):
        candidate = Path(version['candidate'])
        if (candidate/'image.tsv').is_file():
            return candidate
        if candidate.is_file():
            candidate = candidate.parent
        for found in sorted(candidate.glob('**/prepared/image.tsv')) or \
                sorted(candidate.glob('**/image.tsv')):
            return found.parent
        raise SystemExit('no prepared plan under %s' % version['candidate'])
    if not args.package:
        plans = {'image': prepared(image_version), 'changed': prepared(changed)}

    # Both sides use the same file names, so each gets its own guest directory.
    files = {}
    for label, folder in plans.items():
        for path in sorted(folder.iterdir()):
            if path.is_file():
                files['%s/%s' % (label, path.name)] = path
        exported = folder/'export'
        if exported.is_dir():
            for path in sorted(exported.iterdir()):
                if path.is_file():
                    files['%s/export/%s' % (label, path.name)] = path
    for name in ('nginx', 'wrk'):
        source = args.applications/name
        if not source.is_file():
            raise SystemExit('%s lacks %s; build the base first' % (args.applications, name))
        files[name] = source
    if args.image_link:
        image_link = args.image_link
    else:
        # One shared build of the loader, not a per-tree copy: tools.toolchain
        # installs it under the toolchain home and rebuilds only when its inputs
        # change (tools/toolchain/__init__.py:17 HOME, :73 path). The tree's own
        # toolchain/llvm-bpf/bin path is not built by the current tree.
        from tools.toolchain import path as tool_path
        image_link = tool_path('image-link')
    if not image_link.is_file():
        raise SystemExit('%s is missing; build it with '
                         'python3 -m tools.toolchain --target image-link' % image_link)
    files['image-link'] = image_link
    start = out/'start.sh'
    start.write_text(START)
    files['start.sh'] = start
    # The disk the document roots and the nginx logs live on. The composition
    # runtime already keeps one at inputs/workloads/e7/lower.img; reuse it so a
    # Q1 run adds no new base (one image, one base). A caller may name another.
    disk = Path(args.disk) if args.disk else tree/'inputs/workloads/e7/lower.img'
    if not disk.is_file():
        raise SystemExit('%s is missing; build the workload disk first' % disk)
    files['disk.img'] = disk
    script = (LAUNCH
              + 'say loading\n'
              + LOAD.replace('@SECONDS@', str(args.seconds))
              # Stage boundaries are the two publications. Each writes its own
              # timestamp to the serial console, so a stage's duration and the
              # switch's own cost are read from the guest's clock, not inferred.
              + f'$bb sleep {args.switch_one}\n'
              + 'say switch-one-before\n'
              + '$bb cat /proc/uptime > /output/switch-one-before.uptime\n'
              + '/image-link --result /output/one.transaction.json '
                '--cgroup /sys/fs/cgroup/one /changed/image.tsv -- '
                '$bb sleep 1\n'
              + 'say switch-one-after\n'
              + '$bb cat /proc/uptime > /output/switch-one-after.uptime\n'
              + f'$bb sleep {args.switch_all - args.switch_one}\n'
              + 'say switch-all-before\n'
              + '$bb cat /proc/uptime > /output/switch-all-before.uptime\n'
              + '/image-link --result /output/all.transaction.json --cgroup /sys/fs/cgroup/two '
                '/changed/image.tsv -- $bb sleep 1\n'
              + 'say switch-all-after\n'
              + '$bb cat /proc/uptime > /output/switch-all-after.uptime\n'
              + 'wait\n'
              + 'say wrk-done\n'
              + '$bb cat /proc/cpuinfo > /output/cpuinfo\n'
              + '$bb dmesg > /output/dmesg\n'
              + 'echo done > /output/done\n')
    subprocess.run(['sh', '-n'], input=script, text=True, check=True)
    (out/'launch.sh').write_text(script)
    (out/'pair.json').write_text(json.dumps({'package': str(args.package.resolve())})+chr(10)
                                 if args.package else args.pair.read_text())
    from tools.kvm_guest import guest
    extra = ('-cpu', args.cpu, '-drive',
             'if=virtio,format=raw,cache=none,file='+str(disk))
    buffer, active = '', ''
    def serial(process, data):
        nonlocal buffer, active
        buffer += data.decode(errors='replace')
        while '\n' in buffer:
            line, buffer = buffer.split('\n', 1)
            if line.startswith('Q1 '):
                active = line[3:].strip()
                print('q1', active, flush=True)
    guest(out/'staging', out, tree/'inputs'/('aot.bzImage'), files, script, 'q1',
          memory_mib=args.memory, cpus=4, timeout_seconds=args.seconds+600,
          extra_qemu_args=extra, on_serial=serial)
    # The verdicts are read from the guest's own files, so a stage that failed
    # to publish cannot be read as a stage that ran.
    summary = {}
    for name in ('one', 'all'):
        transaction = out/(name+'.transaction.json')
        summary[name+'_transaction'] = (json.loads(transaction.read_text())
                                        if transaction.is_file() else None)
    for stage in ('switch-one', 'switch-all'):
        before, after = out/(stage+'-before.uptime'), out/(stage+'-after.uptime')
        summary[stage+'_seconds'] = (float(after.read_text().split()[0])
                                     - float(before.read_text().split()[0])
                                     if before.is_file() and after.is_file() else None)
    for side in ('one', 'two'):
        report = out/('wrk-'+side+'.txt')
        summary['wrk_'+side] = report.read_text() if report.is_file() else None
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key: value for key, value in summary.items()
                      if key.endswith('_seconds') or key.endswith('_transaction')}, indent=1))
    return 0


if __name__ == '__main__':
    main()