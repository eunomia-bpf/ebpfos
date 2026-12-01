"""Steady-state application costs on alternating pairs or stock/Native/AOT triples.

Clients and servers share four guest vCPUs; all data is on tmpfs. These are
end-to-end CPU/cache costs, not storage-device throughput.
Application executables come from CORE's shared guest base. This driver builds
no application or image. Rates use Native/compiled; latencies use compiled/Native,
so cost ratios above one always mean a slowdown. Raw rates remain available.
Triple reports additionally retain direct AOT/stock,Native/stock,AOT/Native
value ratios; their direction follows the stated metric unit.
"""
import argparse
import csv
import gzip
import json
import os
import re
import shlex
import statistics
import struct
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.eval.workloads.attribution import record_inputs
from tools.kvm_guest import guest
from tools.kvm_guest.memory import pin_vcpus
from tools.common import write_csv_stream
from runtime.measure.host_contention import observe_host, contention_metrics
from tools.kvm_guest.rip_sampler import sample_rips, executed_definitions

SETUP = '''exec 2>/output/controller.stderr
set -e
# A retained whole loaded version holds one program descriptor per loaded
# program (1,023 for the full loop package), and image-link restores the fd
# limit it inherited before it execs that holder. Raise it here, in the script
# that starts image-link, so the limit the holder inherits is the raised one.
# Order matters, and "soft first" is wrong. A guest starts at
# RLIMIT_NOFILE = INR_OPEN_CUR 1024 soft / INR_OPEN_MAX 4096 hard
# (kernel/include/uapi/linux/fs.h), so `ulimit -Sn 65535` is above the
# current hard limit, fails EINVAL, and `set -e` turns that into a dead init
# (job 1678: `sh: error setting limit: Invalid argument`, launch.rc 1, empty
# run/). Raise the hard limit first, then the soft one; repeat, because a
# raised hard limit only lifts the soft one's ceiling. Each step is tolerant
# so a kernel cap that refuses the hard limit still leaves the script running
# at whatever the kernel grants; the load then fails on its own if that is
# too low, which is a real result rather than a dead init.
ulimit -Hn 65535 || :
ulimit -Sn 65535 || :
ulimit -Hn 65535 || :
export PATH=/usr/local/bin:/usr/local/sbin:/usr/bin:/usr/sbin:/bin:/sbin
export LUA_PATH="/usr/local/share/lua/5.1/?.lua"
for app in mkdir chown cat cp grep seq sleep dmesg su uname; do
  if ! command -v "$app" >/dev/null 2>&1; then /bin/busybox ln -s busybox "/bin/$app"; fi
done
if [ ! -e /bin/sh ]; then /bin/busybox ln -s busybox /bin/sh; fi
uname -a > /output/uname
/bin/busybox mkdir -p /tmp /dev/shm
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox mount -t tmpfs none /dev/shm
/bin/busybox chmod 1777 /tmp /dev/shm
mkdir -p /etc
[ -f /etc/passwd ] || echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd
[ -f /etc/group ] || echo 'root:x:0:' > /etc/group
/bin/busybox ip link set lo up
'''
NGINX = '''
command -v nginx > /output/nginx.path
command -v wrk > /output/wrk.path
nginx -V > /output/nginx.version 2>&1
/bin/busybox stat -c '%n %s' "$(command -v nginx)" "$(command -v wrk)" >> /output/application-files.txt
mkdir -p /tmp/nginx/html /tmp/nginx/logs
/bin/busybox dd if=/dev/zero of=/tmp/nginx/html/index.html bs=4096 count=1 2>/dev/null
cat > /tmp/nginx/nginx.conf <<'CONF'
user root;
worker_processes 4;
pid /tmp/nginx/nginx.pid;
error_log /tmp/nginx/logs/error.log warn;
events { worker_connections 1024; }
http { access_log off; sendfile on;
server { listen 127.0.0.1:8080; location / { root /tmp/nginx/html; } } }
CONF
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf
wrk --latency -t4 -c32 -d@WARM@s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>&1
wrk --latency -t4 -c32 -d@DURATION@s http://127.0.0.1:8080/ > /output/nginx.txt 2>&1
cat /tmp/nginx/nginx.pid > /output/nginx.pid
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit
'''
REDIS = '''
for app in redis-server redis-cli redis-benchmark; do command -v "$app"; done > /output/redis.paths
redis-server --version > /output/redis.version
/bin/busybox stat -c '%n %s' "$(command -v redis-server)" "$(command -v redis-cli)" "$(command -v redis-benchmark)" >> /output/application-files.txt
mkdir -p /tmp/redis
redis-server --bind 127.0.0.1 --port 6379 --save '' --appendonly no --daemonize yes --pidfile /tmp/redis/server.pid --dir /tmp/redis --io-threads 4 --io-threads-do-reads yes
for attempt in $(seq 1 100); do
  if redis-cli -h 127.0.0.1 -p 6379 ping > /output/redis.ready 2>/output/redis-ready.stderr; then break; fi
  sleep 0.05
done
grep -qx PONG /output/redis.ready
redis-benchmark -h 127.0.0.1 -p 6379 --threads 4 --seed 42 -t set,get -n 100000 -c 32 -r 100000 -d 256 --csv > /output/redis-warm.csv 2>/output/redis-warm.stderr
redis-benchmark -h 127.0.0.1 -p 6379 --threads 4 --seed 42 -t set,get -n @REQUESTS@ -c 32 -r 100000 -d 256 --csv > /output/redis.csv 2>/output/redis.stderr
redis-cli -h 127.0.0.1 -p 6379 shutdown nosave
'''
POSTGRES = '''
for app in initdb pg_ctl pgbench; do command -v "$app"; done > /output/database.paths
pgbench --version > /output/database.version
/bin/busybox stat -c '%n %s' "$(command -v initdb)" "$(command -v pg_ctl)" "$(command -v pgbench)" "$(command -v postgres)" >> /output/application-files.txt
mkdir -p /tmp/pg/data /tmp/pg/socket
chown -R postgres /tmp/pg
su -s /bin/sh -c 'initdb -D /tmp/pg/data --no-locale -A trust' postgres > /output/database-init.txt 2>&1
su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -l /tmp/pg/server.log -o "-k /tmp/pg/socket -h 127.0.0.1 -c shared_buffers=128MB" -w start' postgres > /output/database-start.txt 2>&1
pgbench -i -s1 -h /tmp/pg/socket -U postgres postgres > /output/database-prepare.txt 2>&1
pgbench --random-seed=42 -n -M prepared -c16 -j4 -T@WARM@ -h /tmp/pg/socket -U postgres postgres > /output/database-warm.txt 2>&1
pgbench --random-seed=42 -n -M prepared -c16 -j4 -T@DURATION@ -r -l --log-prefix=/tmp/pgbench -h /tmp/pg/socket -U postgres postgres > /output/database.txt 2>/output/database.stderr
cat /tmp/pg/data/postmaster.pid > /output/postgres.pid
su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -m fast -w stop' postgres > /output/database-stop.txt 2>&1
cp /tmp/pg/server.log /output/database-server.log
for log in /tmp/pgbench.*; do cp "$log" /output/; done
'''
SQLITE = '''
command -v sqlite3 > /output/database.paths
sqlite3 --version > /output/database.version
/bin/busybox stat -c '%n %s' "$(command -v sqlite3)" >> /output/application-files.txt
for client in 0 1 2 3; do
  sqlite3 /tmp/sqlite-$client.db > /output/database-prepare-$client.txt <<'SQL'
.bail on
PRAGMA journal_mode=WAL;
CREATE TABLE kv(id INTEGER PRIMARY KEY, value TEXT);
WITH RECURSIVE n(x) AS (VALUES(0) UNION ALL SELECT x+1 FROM n WHERE x<999)
INSERT INTO kv SELECT x, printf('%064d',x) FROM n;
BEGIN; UPDATE kv SET value=printf('%064d',id+1); COMMIT;
SQL
done
read start _ < /proc/uptime
pids=''
for client in 0 1 2 3; do
  ( for batch in $(seq 1 100); do echo '.read /sqlite-work.sql'; done ) | sqlite3 /tmp/sqlite-$client.db > /output/database-client-$client.txt 2>&1 &
  pids="$pids $!"
done
for pid in $pids; do wait "$pid"; done
read end _ < /proc/uptime
echo "40000000 $start $end" > /output/database-elapsed.txt
for client in 0 1 2 3; do sqlite3 /tmp/sqlite-$client.db 'PRAGMA integrity_check;' > /output/database-integrity-$client.txt; done
'''


def sqlite_work():
    # 4,000 full-synchronous transactions, 25 writes each, per client.
    lines = ['.bail on', 'PRAGMA synchronous=FULL;']
    for transaction in range(4000):
        lines.append('BEGIN IMMEDIATE;')
        lines.extend("UPDATE kv SET value='%064d' WHERE id=%d;" %
                     (transaction, (transaction*25+item) % 1000) for item in range(25))
        lines.append('COMMIT;')
    return '\n'.join(lines)+'\n'


def launch_for(apps, database, warm, duration, requests):
    selected = {'nginx': NGINX, 'redis': REDIS,
                'database': POSTGRES if database == 'postgres' else SQLITE}
    text = SETUP+'\n'.join(selected[app] for app in apps)
    text += '\necho done > /output/done\ndmesg > /output/dmesg\n'
    return text.replace('@WARM@', str(warm)).replace('@DURATION@', str(duration)).replace('@REQUESTS@', str(requests))


def application_launch(apps, database, warm, duration, requests, *, postgres_integrity=False):
    """Stage the shared bundle's PostgreSQL bootstrap paths and account."""
    launch = launch_for(apps, database, warm, duration, requests)
    if 'database' in apps and database == 'postgres':
        launch=launch.replace('initdb -D /tmp/pg/data','initdb -L /usr/local/pgsql/share -D /tmp/pg/data')
        launch=launch.replace('chown -R postgres /tmp/pg', "mkdir -p /etc\n[ -f /etc/passwd ] || echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd\ngrep -q '^postgres:' /etc/passwd || echo 'postgres:x:1000:1000:postgres:/tmp/pg:/bin/sh' >> /etc/passwd\n[ -f /etc/group ] || echo 'root:x:0:' > /etc/group\ngrep -q '^postgres:' /etc/group || echo 'postgres:x:1000:' >> /etc/group\nchown -R postgres /tmp/pg")
        if postgres_integrity:
            stop = "su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -m fast -w stop'"
            integrity = '''pg_amcheck --install-missing --heapallindexed --parent-check --jobs=4 --progress --verbose -h /tmp/pg/socket -U postgres postgres > /output/database-integrity.txt 2>/output/database-integrity.stderr
echo $? > /output/database-integrity.rc
'''
            launch = launch.replace(stop, 'set +e\n'+integrity+'set -e\n'+stop)
    return launch


def system_description():
    """Read actual boot/preemption/mitigation state before a stock arm."""
    return '''/bin/busybox mkdir -p /output/system
for system_item in cmdline:/proc/cmdline modules:/proc/modules release:/proc/sys/kernel/osrelease clocksource:/sys/devices/system/clocksource/clocksource0/current_clocksource preempt:/sys/kernel/debug/sched/preempt realtime:/sys/kernel/realtime; do
 system_name=${system_item%%:*}; system_path=${system_item#*:}
 if /bin/busybox cat "$system_path" > "/output/system/$system_name" 2> "/output/system/$system_name.stderr"; then
  echo 0 > "/output/system/$system_name.rc"
 else echo $? > "/output/system/$system_name.rc"; fi
done
for system_path in /sys/devices/system/cpu/vulnerabilities/*; do
 [ -f "$system_path" ] || continue
 system_name=${system_path##*/}
 if /bin/busybox cat "$system_path" > "/output/system/mitigation-$system_name" 2> "/output/system/mitigation-$system_name.stderr"; then
  echo 0 > "/output/system/mitigation-$system_name.rc"
 else echo $? > "/output/system/mitigation-$system_name.rc"; fi
done
'''


def observed_launch(text, *, describe_system=False,compress_counts=False):
    """Bracket the complete application arm with the shared load observer."""
    return ((system_description() if describe_system else '')+
            '/bin/busybox cat /proc/meminfo > /output/meminfo-before-apps\n'
            '( echo 1 > /proc/sys/kernel/bpf_stats_enabled ) 2>/output/bpf-stats-enable.stderr\n'
            'echo $? > /output/bpf-stats-enable.rc\n'
            'PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 /measure-observations.py '
            '--guest-bpf-stats --definitions /definition-programs.json --stop-file /output/program-counts-stop '
            +('--output /output/program-counts.jsonl.gz > /output/program-counts.stdout 'if compress_counts else'> /output/program-counts.jsonl ')+
            '2>/output/program-counts.stderr &\n'
            'stats_pid=$!\n'
            '/bin/busybox cat /proc/stat > /output/contention-start.stat\n'
            'echo CASE_APPLICATIONS_START > /dev/console\n'+text+
            '\nset +e\n/bin/busybox touch /output/program-counts-stop\nwait "$stats_pid"\n'
            'echo $? > /output/program-counts.rc\n'
            '/bin/busybox cat /proc/meminfo > /output/meminfo-after-apps\n'
            '/bin/busybox cat /proc/stat > /output/contention-end.stat\n'
            'echo CASE_APPLICATIONS_END > /dev/console\n')


def require_static_binary(path):
    """The minimal guest has no dynamic loader: inspect ELF before a boot."""
    header = struct.Struct('<16sHHIQQQIHHHHHH')
    program = struct.Struct('<IIQQQQQQ')
    with path.open('rb') as stream:
        raw = stream.read(header.size)
        if len(raw) != header.size:
            raise ValueError('application has no complete ELF header: '+str(path))
        fields = header.unpack(raw)
        ident, kind, machine = fields[:3]
        if ident[:6] != b'\x7fELF\x02\x01' or machine != 62 or kind not in (2,3):
            raise ValueError('application is not an x86-64 executable: '+str(path))
        if fields[9] != program.size or not fields[10]:
            raise ValueError('application program-header format unsupported: '+str(path))
        stream.seek(fields[5])
        raw = stream.read(fields[9]*fields[10])
        if len(raw) != fields[9]*fields[10]:
            raise ValueError('application program headers truncated: '+str(path))
        segments = list(program.iter_unpack(raw))
        if any(segment[0] == 3 for segment in segments):
            raise ValueError('application requires a dynamic loader: '+str(path))
        for segment in segments:
            if segment[0] != 2:
                continue
            stream.seek(segment[2])
            dynamic = stream.read(segment[5])
            for offset in range(0,len(dynamic),16):
                tag, _ = struct.unpack_from('<qQ',dynamic,offset)
                if tag == 0:
                    break
                if tag == 1:
                    raise ValueError('application requires shared libraries: '+str(path))


def runtime_dependencies(files, roots):
    """Resolve an application's ELF closure and rebase staged library roots."""
    def is_elf(path):
        with path.open('rb') as stream:
            return stream.read(4) == b'\x7fELF'

    paths = list(set(files.values()))
    with ThreadPoolExecutor() as pool:
        elf = [path for path, valid in zip(paths, pool.map(is_elf, paths)) if valid]
    search = sorted({str(path.parent) for path in elf})
    environment = dict(os.environ, LD_LIBRARY_PATH=':'.join(search))
    roots = sorted(roots, key=lambda row: len(str(row[0])), reverse=True)

    def dependencies(path):
        done = subprocess.run(['ldd', str(path)], text=True, env=environment, capture_output=True)
        if done.returncode:
            require_static_binary(path)
            return {}
        result = {}
        for line in done.stdout.splitlines():
            fields = line.split('=>')[-1].strip().split()
            if not fields or not fields[0].startswith('/'):
                continue
            source = Path(fields[0])
            destination = str(source).lstrip('/')
            for root, prefix in roots:
                try:
                    destination = str(Path(prefix)/source.relative_to(root))
                    break
                except ValueError:
                    continue
            result[destination] = source
        return result

    result = {}
    with ThreadPoolExecutor() as pool:
        for mapped in pool.map(dependencies, elf):
            result.update(mapped)
    return result


def runtime_library_path(files):
    """Guest search directories of the collected ELF files, including vendors."""
    def directory(item):
        name, path = item
        with path.open('rb') as stream:
            return '/'+str(Path(name).parent) if stream.read(4) == b'\x7fELF' else None
    with ThreadPoolExecutor() as pool:
        return ':'.join(sorted({name for name in pool.map(directory, files.items()) if name}))


def postgres_runtime_files(directory, binaries):
    """Stage standard PostgreSQL extensions and their host-built ELF closure."""
    library = directory/'pg-lib'
    files = {'usr/local/pgsql/lib/'+str(path.relative_to(library)): path
             for path in library.rglob('*') if path.is_file()}
    inputs = dict(files, **{str(path):path for path in binaries})
    files.update(runtime_dependencies(inputs, ((library, 'usr/local/pgsql/lib'),)))
    return files


def ros2_runtime_files(directory):
    """The standard ROS 2 payload and Python runtime in the one app base."""
    prefix = directory/'opt/ros/kilted'
    sources = [prefix/'lib', prefix/'share', prefix/'bin', prefix/'opt',
               directory/'usr/lib/python3/dist-packages',
               directory/'usr/lib/x86_64-linux-gnu',
               Path('/usr/lib/python3.12'), Path('/usr/lib/python3/dist-packages')]

    def stage(root):
        files = {}
        for path in root.rglob('*'):
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            try:
                destination = str(path.relative_to(directory))
            except ValueError:
                destination = str(path).lstrip('/')
            files[destination] = path
        return files

    files = {'usr/bin/python3.12': Path('/usr/bin/python3.12')}
    with ThreadPoolExecutor() as pool:
        for mapped in pool.map(stage, sources):
            for destination, source in mapped.items():
                files.setdefault(destination, source)
    files.update(runtime_dependencies(files, ((directory, ''),)))
    return files


def python_runtime_files():
    """Reuse the installed Python runtime for syscall observations; no compilation."""
    library = Path('/usr/lib/python3.12')
    files = {'usr/bin/python3.12': Path('/usr/bin/python3.12')}
    files.update({str(p).lstrip('/'):p for p in library.rglob('*')
                  if p.is_file() and '__pycache__' not in p.parts})
    files.update(runtime_dependencies(files, ()))
    return files


def measurement_files(tree, out):
    """Program names are a partial join; direct static AOT execution can be absent."""
    rows = json.loads((tree/'inputs/export/manifest.json').read_text())
    definitions = out/'definition-programs.json'
    definitions.write_text(json.dumps([dict(program=r.get('program') or r['function'],function=r['function'])
                                      for r in rows])+'\n')
    return dict(python_runtime_files(), **{
        'measure-observations.py':ROOT/'runtime/measure/host_contention.py',
        'definition-programs.json':definitions})


# The aot arm of a run with --package: the whole measured launch runs as the published child of one
# global image-link of the package (component versions of the running image).
PACKAGE_LAUNCH = '''exec 2>/output/launcher.stderr
ulimit -Hn 65535 || :
ulimit -Sn 65535 || :
ulimit -Hn 65535 || :
export PATH=/usr/local/bin:/usr/local/sbin:/usr/bin:/usr/sbin:/bin:/sbin
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --load-verified-tiers /switch/image.tsv -- /bin/busybox sh /workload.sh > /output/publication.stdout 2> /output/publication.stderr
echo $? > /output/publication.rc
'''


def package_files(package, raw, launch):
    """Guest files of the arm that publishes PACKAGE and then runs LAUNCH as /workload.sh."""
    from tools.toolchain import HOME
    supplied = json.loads((package/'files.json').read_text())
    files = {'switch/'+name: Path(source).resolve() for name, source in supplied.items()}
    (raw/'workload.sh').write_text(launch)
    files['workload.sh'] = raw/'workload.sh'
    # a copy: the toolchain's loader can be replaced while a cohort runs (job 3384)
    import shutil
    shutil.copy2(HOME/'llvm-bpf/bin/image-link', raw/'image-link')
    files['usr/local/bin/image-link'] = raw/'image-link'
    return files


def loader_capture_files(tree, package, output, scope='global'):
    """Stage the retained bpftool and metadata, with no tool build."""
    binary=tree/'build/tools/bpf/bpftool/bpftool'
    files={'usr/local/bin/bpftool':binary}
    files.update(runtime_dependencies(files,()))
    if package is None:return files
    for name in ('files.json','entries.json','catalog.json','catalog.json.gz'):
        path=package/name
        if path.exists():files['switch/'+name]=path
    for operation in ('publish','unlink'):
        path=output/(operation+'-package.json')
        path.write_text(json.dumps(dict(id=package.parent.name+'/candidate',scope=scope,
            files=str(package/'files.json'),evidence_basis='Actual retained package; exposed guest inventories are partial'),indent=2)+'\n')
        files['switch/'+path.name]=path
    return files


def loader_capture_command(label, image, run, moment, transaction, sequence='', *,
                           jit_programs=(),release_trace_offset=None,callback_offsets=None,
                           work_functions=()):
    root='/output/capture/'+label+'/'+image+'/'+run
    options=''.join(' --capture-jit-program '+shlex.quote(name) for name in jit_programs)
    options+=''.join(' --capture-work-function '+shlex.quote(name) for name in work_functions)
    if release_trace_offset is not None:options+=' --capture-release-trace-offset '+str(release_trace_offset)
    if callback_offsets:
        options+=' --capture-callback-work-offset '+str(callback_offsets['work'])
        options+=' --capture-callback-function-offset '+str(callback_offsets['function'])
        members={key:value for key,value in callback_offsets.items()if key not in ('work','function')}
        if members:options+=' --capture-callback-object-offsets '+shlex.quote(json.dumps(members))
    setup=''
    if moment=='live' and release_trace_offset is not None:
        from runtime.measure.native_trace import tracefs_mount
        setup=tracefs_mount()
    return (setup+'/usr/bin/python3.12 /measure-observations.py --guest-loader-capture --moment '+moment+
            ' --output '+shlex.quote(root)+('/"'+sequence+'"' if sequence else '')+
            (' --transaction '+transaction if transaction else '')+options+'\n')


def application_files(directory, apps, database, *, postgres_tools=()):
    """Map CORE's once-built bundle; reject a partial bundle before booting."""
    groups={'nginx':('nginx','wrk'), 'redis':('redis-server','redis-cli','redis-benchmark'),
            'database':('postgres','initdb','pg_ctl','pgbench',*postgres_tools) if database=='postgres' else ('sqlite3',)}
    files={}
    for app in apps:
        for name in groups[app]:
            path=directory/name
            if not path.is_file():
                raise ValueError('CORE application bundle is incomplete: '+str(path))
            files['usr/local/bin/'+name]=path
    dynamic_postgres = 'database' in apps and database == 'postgres' and (directory/'pg-lib').is_dir()
    postgres_binaries = {directory/name for name in groups['database']} if dynamic_postgres else set()
    with ThreadPoolExecutor() as pool:
        list(pool.map(require_static_binary, (path for path in files.values() if path not in postgres_binaries)))
    if dynamic_postgres:
        files.update(postgres_runtime_files(directory, postgres_binaries))
    if 'nginx' in apps:
        module=directory/'wrk.lua'
        if not module.is_file():
            # CORE's existing canonical build already contains wrk's Lua module.
            modules=list(directory.glob('_build/wrk-*/src/wrk.lua'))
            if len(modules)!=1:
                raise ValueError('CORE wrk Lua module missing: '+str(directory))
            module=modules[0]
        files['usr/local/share/lua/5.1/wrk.lua']=module
    if 'database' in apps and database=='postgres':
        share=directory/'pg-share'
        if not (share/'postgres.bki').is_file():
            raise ValueError('CORE PostgreSQL share/bootstrap files missing: '+str(share))
        files.update({'usr/local/pgsql/share/'+str(p.relative_to(share)):p
                      for p in share.rglob('*') if p.is_file()})
    return files


def count_executed(tree, out, image, rips, sampler):
    """Count the distinct running definitions a workload reached, once each.

    The population is the tree's own definition census (the inventory rows
    the image was built from), and a sample counts for a definition when its
    address falls inside that function in the image's symbol table. Samples
    in no text symbol are user space, JIT or module code and are reported
    separately, not as unexecuted definitions.
    """
    definitions = set()
    for path in json.loads((tree/'inputs/measurement.json').read_text())['definitions']:
        with open(path) as stream:
            definitions.update(row['function'] for row in csv.DictReader(stream, delimiter='\t'))
    (out/'rips.txt').write_text(''.join(f'{rip:x}\n' for rip in rips))
    observed = executed_definitions(rips, vmlinux=tree/'inputs'/(image+'.vmlinux'),
                                    definitions=definitions)
    with (out/'executed-counts.csv').open('w', newline='') as stream:
        write_csv_stream(stream, [dict(function=name, samples=count)
                                  for name, count in sorted(observed['counts'].items(),
                                                            key=lambda row:(-row[1], row[0]))],
                         ['function', 'samples'])
    report = dict(image=image, samples=len(rips), interval_seconds=sampler.get('interval_seconds'),
                  sampling_wall_seconds=sampler.get('wall_seconds'),
                  population='tree definition census', population_definitions=len(definitions),
                  distinct_definitions_observed=observed['distinct'],
                  samples_in_definitions=observed['samples_in_definitions'],
                  samples_in_image_text_outside_census=observed['samples_in_other_text'],
                  samples_in_no_text_symbol=observed['samples_unnamed'],
                  window=sampler.get('window'), scope=sampler.get('scope'), sampler=sampler,
                  bias=sampler.get('bias', ('time-based QMP sampling of every vCPU through `info registers -a`; '
                        'each round stops all vCPUs, so an idle vCPU is sampled too. It is '
                        'not exit-biased and not a frequency estimate.')))
    (out/'executed-counts.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report), flush=True)
    return report


def read(raw, name):
    return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()


def parse(raw, apps, database):
    if read(raw, 'done').strip() != 'done':
        raise ValueError('application guest did not complete')
    rows = {}
    def add(name, value, unit, rate=False, errors=None):
        if not value > 0:
            raise ValueError('nonpositive application result: '+name)
        rows[name] = dict(value=value, unit=unit, rate=rate, errors=errors or {})
    for nginx_app in ('nginx','peer'):
        if nginx_app not in apps:continue
        text = read(raw, nginx_app+'.txt')
        errors = re.search(r'Socket errors: connect (\d+), read (\d+), write (\d+), timeout (\d+)', text)
        http = re.search(r'Non-2xx or 3xx responses: (\d+)', text)
        if ('Socket errors:' in text and not errors) or ('Non-2xx or 3xx responses:' in text and not http):
            raise ValueError('malformed nginx error counts')
        counts=dict(zip(('connect_errors','read_errors','write_errors','timeouts'),
                        map(int,errors.groups()) if errors else (0,0,0,0)))
        counts['http_errors']=int(http[1]) if http else 0
        add(nginx_app+'.requests', float(re.search(r'Requests/sec:\s+([\d.]+)', text)[1]), 'requests/s', True, counts)
        p99 = re.search(r'^\s*99%\s+([\d.]+)(us|ms|s)\b', text, re.M)
        add(nginx_app+'.p99', float(p99[1])*{'us':0.001,'ms':1,'s':1000}[p99[2]], 'ms', errors=counts)
    if 'redis' in apps:
        if read(raw, 'redis.ready').strip() != 'PONG':
            raise ValueError('redis readiness failed')
        redis_text=read(raw,'redis.csv')
        if re.search(r'Error from server|error:', redis_text+'\n'+read(raw,'redis.stderr'),re.I):
            raise ValueError('redis benchmark error')
        for row in csv.reader(redis_text.splitlines()):
            if row and row[0] in ('SET', 'GET'):
                mode = 'redis.'+row[0].lower()
                add(mode, float(row[1]), 'requests/s', True)
                if len(row) >= 8:
                    add(mode+'.p99', float(row[6]), 'ms')
        if not all('redis.'+mode in rows for mode in ('set', 'get')):
            raise ValueError('redis SET or GET result missing')
    if 'database' in apps:
        if database == 'postgres':
            text = read(raw, 'database.txt')
            failures = re.search(r'number of failed transactions:\s*(\d+)', text)
            if (failures and int(failures[1])) or re.search(r'ERROR|FATAL', read(raw,'database.stderr')):
                raise ValueError('pgbench transaction failure')
            add('postgres.transactions', float(re.findall(r'^tps = ([\d.]+)', text,re.M)[-1]), 'transactions/s', True)
            add('postgres.latency', float(re.search(r'latency average = ([\d.]+) ms',text)[1]), 'ms')
            latencies=[]
            for logfile in raw.glob('pgbench.*.gz'):
                with gzip.open(logfile,'rt') as stream:
                    for line in stream:
                        columns=line.split()
                        if len(columns)<3 or not columns[2].isdigit():
                            raise ValueError('failed or malformed pgbench transaction log')
                        latencies.append(int(columns[2])/1000)
            if not latencies:
                raise ValueError('pgbench transaction latency log missing')
            latencies.sort()
            add('postgres.p99',latencies[(99*len(latencies)+99)//100-1],'ms')
        else:
            for client in range(4):
                if read(raw, 'database-integrity-'+str(client)+'.txt').strip() != 'ok':
                    raise ValueError('SQLite integrity failure')
            count,start,end = read(raw, 'database-elapsed.txt').split()
            add('sqlite.updates', int(count)/(float(end)-float(start)), 'updates/s', True)
    return rows


def checkpoint(raw, rows):
    paired = 'cost_ratio' in rows[0]
    groups = {}
    for row in rows:
        groups.setdefault(row['mode'], []).append(row)
    with (raw/('pairs.csv' if paired else 'arms.csv')).open('w',newline='') as stream:
        write_csv_stream(stream, rows, list(rows[0]))
    summary=[]
    for mode,samples in sorted(groups.items()):
        if not paired:
            values=[r['value'] for r in samples]
            summary.append(dict(mode=mode,arms=len(samples),unit=samples[0]['unit'],
                system=samples[0]['system'],value_median=statistics.median(values),
                value_min=min(values),value_max=max(values)))
            continue
        ratios=[r['cost_ratio'] for r in samples]
        summary.append(dict(mode=mode,pairs=len(samples),unit=samples[0]['unit'],
                            request_error_pairs=sum(any(r.get(side+'_'+kind,0) for side in ('stock','native','aot') for kind in ('connect_errors','read_errors','write_errors','timeouts','http_errors')) for r in samples),
                            cost_ratio_median=statistics.median(ratios),cost_ratio_min=min(ratios),cost_ratio_max=max(ratios)))
        if 'stock' in samples[0]:
            for field in ('aot_over_stock','native_over_stock','aot_over_native'):
                values=[r[field] for r in samples]
                summary[-1].update({field+'_median':statistics.median(values),
                    field+'_min':min(values),field+'_max':max(values)})
    (raw/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path,required=True)
    parser.add_argument('--run',required=True)
    parser.add_argument('--quiet-lock',type=Path,help='hold the shared task quiet marker for this timed cohort')
    parser.add_argument('--pairs',type=int,default=10)
    parser.add_argument('--single-image',choices=('native','aot'),
                        help='measure one installed image slot for each repetition; report arms, no paired ratio')
    parser.add_argument('--system-label',help='actual system label for the single-image arm, such as stock Linux')
    parser.add_argument('--stock-kernel',type=Path,
                        help='run ten stock/native/aot triples using this prebuilt baseline input')
    parser.add_argument('--cpus',default='0-3')
    parser.add_argument('--pin-vcpus',action='store_true',
                        help='pin each guest vCPU to its corresponding selected host CPU and retain the mapping')
    parser.add_argument('--apps',nargs='+',choices=('nginx','redis','database'),default=['nginx','redis','database'])
    parser.add_argument('--database',choices=('postgres','sqlite'),default='postgres')
    parser.add_argument('--duration',type=int,default=30)
    parser.add_argument('--warmup',type=int,default=5)
    parser.add_argument('--redis-requests',type=int,default=1000000)
    parser.add_argument('--applications',type=Path,help='CORE once-built static binary bundle (including pg-share for PostgreSQL)')
    parser.add_argument('--base-receipt',type=Path,help='CORE guest-userspace build receipt to retain with inputs')
    parser.add_argument('--package',type=Path,
                        help='package (files.json) built for the aot image, published globally before the aot arm runs; the native arm is unchanged')
    parser.add_argument('--summarize-only',action='store_true')
    parser.add_argument('--resume',action='store_true',help='reuse complete exports and collect only missing arms')
    parser.add_argument('--sample', action='store_true',
                        help='count executed definitions: sample every vCPU through QMP for the arm')
    parser.add_argument('--interval', type=float, default=0.1,
                        help='seconds between sampling rounds (each round stops all vCPUs)')
    parser.add_argument('--dry-run', action='store_true', help='map existing application files and print launch; no guest or build')
    parser.add_argument('--wait-for', type=Path, help='start on the restored image marker')
    args=parser.parse_args()
    if args.dry_run:
        files = application_files(args.applications.resolve(), args.apps, args.database) if args.applications else {}
        files.update(python_runtime_files())
        files['measure-observations.py'] = ROOT/'runtime/measure/host_contention.py'
        script = observed_launch(application_launch(args.apps, args.database, args.warmup,
                                                    args.duration, args.redis_requests),
                                 describe_system=bool(args.system_label or args.stock_kernel))
        subprocess.run(['bash', '-n'], input=script, text=True, check=True)
        print(json.dumps(dict(pairs=args.pairs, order='stock/native/aot' if args.stock_kernel else args.single_image or 'alternating native/aot',
            stock_kernel=str(args.stock_kernel) if args.stock_kernel else None,
            system=args.system_label,
            files={name:str(path) for name,path in files.items()}, launch=script,
            host_observation='shared per-arm load, vCPU scheduling and guest CPU counters')))
        return
    if args.wait_for:
        from tools.aot.tree import wait_and_build
        code = wait_and_build(args.tree, '04-isolation', args.wait_for,
            args.tree/'raw/restore-dispatch'/args.run, wait_only=True,
            kernel_revision='c6426300d8')
        if code:
            raise SystemExit(code)
    if len(args.apps)!=len(set(args.apps)):
        parser.error('each application may be selected only once')
    if min(args.pairs,args.duration,args.warmup,args.redis_requests)<=0:
        parser.error('pair and workload counts must be positive')
    tree=args.tree.resolve();raw=tree/'raw/attribution'/args.run
    raw.mkdir(parents=True,exist_ok=True)
    if not (args.summarize_only or args.resume) and any(raw.iterdir()):
        parser.error('run directory contains prior data; choose a new run name')
    subprocess.run(['taskset','-cp',args.cpus,str(__import__('os').getpid())],check=True,stdout=subprocess.DEVNULL)
    files={}
    if not args.summarize_only:
        files.update(measurement_files(tree,raw))
        launch=launch_for(args.apps,args.database,args.warmup,args.duration,args.redis_requests)
        if args.applications:
            files.update(application_files(args.applications.resolve(),args.apps,args.database))
            if 'database' in args.apps and args.database=='postgres':
                launch=application_launch(args.apps,args.database,args.warmup,args.duration,args.redis_requests)
        launch = observed_launch(launch,describe_system=bool(args.system_label or args.stock_kernel))
        subprocess.run(['bash','-n'],input=launch,text=True,check=True)
        if args.resume:
            if (raw/'launch.sh').read_text()!=launch:
                raise ValueError('resume workload parameters differ from frozen launch')
        else:
            (raw/'launch.sh').write_text(launch)
        if 'database' in args.apps and args.database=='sqlite':
            sql=raw/'sqlite-work.sql'
            if not args.resume:
                sql.write_text(sqlite_work())
            files['sqlite-work.sql']=sql
        arm_package = package_files(args.package.resolve(),raw,launch) if args.package else {}
        extra=[Path(__file__),raw/'launch.sh',*files.values(),*arm_package.values()]
        if args.stock_kernel:extra.append(args.stock_kernel)
        if args.base_receipt:
            extra.append(args.base_receipt)
        if args.applications and (args.applications/'applications.json').is_file():
            extra.append(args.applications/'applications.json')
        if not args.resume:
            record_inputs(tree,raw,args.cpus,extra=extra)
        metadata=json.loads((raw/'inputs.json').read_text())
        if args.resume:
            if metadata['cpus']!=args.cpus:
                raise ValueError('resume CPU set differs from original run')
            recorded={Path(r['path']):r for r in metadata['artifacts'] if not r.get('missing')}
            for target,path in list(files.items()):
                original=path.resolve()
                if original not in recorded:
                    matches=[p for p in recorded if p.name==path.name]
                    if len(matches)!=1:
                        raise ValueError('resume input path changed: '+str(path))
                    original=matches[0]
                stat=original.stat();record=recorded[original]
                if (stat.st_size,stat.st_mtime_ns)!=(record['bytes'],record['mtime_ns']):
                    raise ValueError('resume input changed: '+str(original))
                files[target]=original
            original=(raw/'launch.sh').resolve();stat=original.stat();record=recorded[original]
            if (stat.st_size,stat.st_mtime_ns)!=(record['bytes'],record['mtime_ns']):
                raise ValueError('frozen launch attributes changed')
        kernels={image:tree/'inputs'/(image+'.bzImage')
                 for image in ((args.single_image,) if args.single_image else ('native','aot'))}
        if args.stock_kernel:kernels['stock']=args.stock_kernel.resolve()
        expected_images={image:next((r['bytes'],r['mtime_ns']) for r in metadata['artifacts']
                                   if r['path']==str(path.resolve())) for image,path in kernels.items()}
    source_states={}
    if not args.summarize_only:
        for path in (*files.values(),*arm_package.values()):
            stat=path.stat();source_states[path]=(stat.st_size,stat.st_mtime_ns)
    def unchanged_sources():
        for path,expected in source_states.items():
            stat=path.stat()
            if (stat.st_size,stat.st_mtime_ns)!=expected:
                raise ValueError('application input changed during cohort: '+str(path))
    expected_base=None
    cycles=sorted(int(p.name[5:]) for p in raw.glob('cycle*') if p.is_dir() and p.name[5:].isdigit()) if args.summarize_only else range(args.pairs)
    rows=[]
    for cycle in cycles:
        arms={};order=('native','aot') if cycle%2==0 else ('aot','native')
        if args.single_image:order=(args.single_image,)
        if args.stock_kernel:order=('stock','native','aot')
        for image in order:
            out=raw/('cycle'+str(cycle))/image
            out.mkdir(parents=True,exist_ok=True)
            if not args.summarize_only and not (args.resume and (out/image/'done.gz').is_file()):
                if args.resume and any(out.iterdir()):
                    raise ValueError('partial guest retained; refusing to overwrite '+str(out))
                unchanged_sources()
                kernel=kernels[image]
                stat=kernel.stat()
                state=(stat.st_size,stat.st_mtime_ns)
                if state!=expected_images[image]:
                    raise ValueError('kernel image changed before application boot')
                (out/'image.json').write_text(json.dumps(dict(image=image,path=str(kernel),bytes=state[0],mtime_ns=state[1]))+'\n')
                with tempfile.TemporaryDirectory(prefix='perf-pinning-',dir='/var/tmp') as control:
                    qmp=Path(control)/'qmp.sock'
                    pinned=[]; serial=bytearray()
                    started, stop = threading.Event(), threading.Event()
                    def pin(process,data):
                        if (args.pin_vcpus or args.sample) and not pinned:
                            pinned.extend(pin_vcpus(qmp,sorted(os.sched_getaffinity(0))))
                            (out/'pinning.json').write_text(json.dumps(pinned,indent=2)+'\n')
                        serial.extend(data)
                        if b'CASE_APPLICATIONS_START' in serial: started.set()
                        if b'CASE_APPLICATIONS_END' in serial: stop.set()
                        del serial[:-256]
                    placement=dict(on_serial=pin)
                    if args.pin_vcpus or args.sample:
                        placement['extra_qemu_args']=('-qmp',f'unix:{qmp},server=on,wait=off')
                    # The whole guest run is time-sampled at one interval, every
                    # vCPU, on the workload's own start/end markers: an
                    # executed-definition population, not exit-biased.
                    rips, sampler = [], {}
                    rounds = int(len(args.apps)*(args.warmup+args.duration)/args.interval)+16
                    def collect():
                        while not stop.is_set() and not started.wait(.1):
                            pass
                        if not stop.is_set():
                            begin = time.monotonic()
                            sample_rips(qmp, rounds, 0, rips, stop, args.interval,
                                        diagnostics=sampler)
                            sampler.update(samples=len(rips), interval_seconds=args.interval,
                                           wall_seconds=time.monotonic()-begin,
                                           window='CASE_APPLICATIONS_START to CASE_APPLICATIONS_END',
                                           scope='all guest vCPUs, every service and client in the arm')
                    sampler_thread = threading.Thread(target=collect) if args.sample else None
                    observer=threading.Thread(target=observe_host,args=(out,pinned,started,stop))
                    observer.start()
                    if sampler_thread: sampler_thread.start()
                    try:
                        guest(out,out,kernel,*((dict(files,**arm_package),PACKAGE_LAUNCH) if args.package and image=='aot' else (files,launch)),image,
                              memory_mib=2048,timeout_seconds=max(900,args.duration*len(args.apps)+600),
                              staging_root=raw/'staging',**placement)
                    finally:
                        stop.set()
                        if sampler_thread: sampler_thread.join()
                        observer.join()
                        (out/'contention.json').write_text(json.dumps(contention_metrics(out,run=out/image),indent=2)+'\n')
                    if args.sample:
                        count_executed(tree, out, image, rips, sampler)
                unchanged_sources()
                stat=kernel.stat()
                if (stat.st_size,stat.st_mtime_ns)!=state:
                    raise ValueError('kernel image changed during application boot')
            metrics=parse(out/image,args.apps,args.database)
            if not args.summarize_only and not (out/'metrics.json').exists():
                (out/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
            arms[image]=metrics
            identity=sorted(read(out/image,'application-files.txt').splitlines())
            if expected_base is None:
                expected_base=identity
            elif identity!=expected_base:
                raise ValueError('guest application file attributes changed within the paired cohort')
        if args.single_image:
            for mode,metric in sorted(arms[args.single_image].items()):
                rows.append(dict(pair=cycle,image=args.single_image,
                    system=args.system_label or args.single_image,mode=mode,
                    unit=metric['unit'],value=metric['value'],rate=metric['rate'],
                    **{args.single_image+'_'+kind:metric.get('errors',{}).get(kind,0)
                       for kind in ('connect_errors','read_errors','write_errors','timeouts','http_errors')}))
            print(json.dumps(dict(completed_arms=len(cycles) if args.summarize_only else cycle+1,
                                  summary=checkpoint(raw,rows))),flush=True)
            continue
        native_base=read(raw/('cycle'+str(cycle))/'native/native','application-files.txt')
        aot_base=read(raw/('cycle'+str(cycle))/'aot/aot','application-files.txt')
        if sorted(native_base.splitlines())!=sorted(aot_base.splitlines()):
            raise ValueError('paired guest application file attributes changed')
        if arms['native'].keys()!=arms['aot'].keys():
            raise ValueError('paired applications reported different metric sets')
        for mode,native in sorted(arms['native'].items()):
            aot=arms['aot'][mode]
            if (native['unit'],native['rate'])!=(aot['unit'],aot['rate']):
                raise ValueError('paired application units differ')
            cost=native['value']/aot['value'] if native['rate'] else aot['value']/native['value']
            row=dict(pair=cycle,order='-'.join(order),mode=mode,unit=native['unit'],
                     native=native['value'],aot=aot['value'],rate=native['rate'],cost_ratio=cost)
            if args.stock_kernel:
                stock=arms['stock'][mode]
                row.update(stock=stock['value'],aot_over_stock=aot['value']/stock['value'],
                    native_over_stock=native['value']/stock['value'],aot_over_native=aot['value']/native['value'])
            for side,metric in arms.items():
                metric=metric[mode]
                row.update({side+'_'+kind:metric.get('errors',{}).get(kind,0)
                            for kind in ('connect_errors','read_errors','write_errors','timeouts','http_errors')})
            rows.append(row)
        summary=checkpoint(raw,rows)
        print(json.dumps(dict(completed_pairs=len({row["pair"] for row in rows}),summary=summary)),flush=True)

    if any(r.get(side+'_'+kind,0) for r in rows for side in ('stock','native','aot')
           for kind in ('connect_errors','read_errors','write_errors','timeouts','http_errors')):
        raise ValueError('application request errors recorded; full results retained')


if __name__=='__main__':
    from tools.common import quiet_main
    quiet_main(main)
