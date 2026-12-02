"""One Native memory boot and one Native-plus-component application-switch cohort, no image build."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('existing_together', ROOT/'experiments/usecases/pg-point-read/ext4_together.py')
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
from runtime.measure.native_trace import capture_start, capture_end


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def package_files(package):
    return {name:Path(source) for name, source in json.loads((package/'files.json').read_text()).items()}


def static_sizes(package):
    from elftools.elf.elffile import ELFFile
    mapping = package_files(package)
    rows = [line.split('\t') for line in (package/'image.tsv').read_text().splitlines() if line]
    paths = {mapping[row[0]] for row in rows}
    def one(path):
        data = gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_bytes()
        elf = ELFFile(io.BytesIO(data))
        sections = [dict(name=section.name, bytes=int(section['sh_size']), flags=int(section['sh_flags']))
                    for section in elf.iter_sections() if section['sh_flags'] & 2]
        return dict(path=str(path), stored_bytes=path.stat().st_size, elf_bytes=len(data), sections=sections,
                    allocated_code_bytes=sum(s['bytes'] for s in sections if s['flags'] & 4),
                    allocated_data_bytes=sum(s['bytes'] for s in sections if not s['flags'] & 4))
    with ThreadPoolExecutor() as pool:
        objects = list(pool.map(one, sorted(paths)))
    return dict(objects=objects, object_count=len(objects), plan_rows=len(rows),
                allocated_code_bytes=sum(o['allocated_code_bytes'] for o in objects),
                allocated_data_bytes=sum(o['allocated_data_bytes'] for o in objects),
                boundary='ELF SHF_ALLOC sections; runtime JIT and map observations are recorded separately')


def guest_script(a, files):
    _, text = shared.base.prepare(a.seconds)
    begin = text.index('pgbench --random-seed=42')
    end = text.index('cat /tmp/pg/data/postmaster.pid')
    place = lambda value: re.sub(r'/tmp/pg(?!bench)', '/data/pg', value).replace(' -S -c16', ' -c16')
    setup = place(text[:begin])
    mark = '/bin/busybox mkdir -p /sys/fs/cgroup\n'
    setup = setup.replace(mark, '/bin/busybox mkdir -p /data\n/bin/busybox mount -t ext4 /dev/vda /data\n'+mark, 1)
    pg_warm = place(text[begin:end].splitlines()[0])
    shutdown = place(text[end:].replace('for log in /tmp/pgbench.*; do cp "$log" /output/; done', ''))
    ng = shared.pg.service_parts('nginx')
    rd = shared.pg.service_parts('redis')
    setup += 'mkdir -p /sys/fs/cgroup/nginx-wakeup /sys/fs/cgroup/redis-wakeup /sys/fs/bpf /tmp/ref /data/nginx /data/redis /run /output/check\n'
    setup += '/bin/busybox dd if=/dev/zero of=/tmp/ref/index.html bs=4096 count=1 2>/dev/null\n'
    setup += ng[0].replace('/tmp/nginx', '/data/nginx')
    setup += rd[0].replace('/tmp/redis', '/data/redis').replace('--appendonly no', '--appendonly yes --appendfsync everysec')
    setup += '/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'
    setup += '( '+pg_warm+' ) & p=$!\n( '+ng[1]+' ) & n=$!\n( '+rd[1]+' ) & r=$!\nwait $p; wait $n; wait $r\n'
    if a.image == 'native-component':
        setup += 'mkdir -p /sys/fs/cgroup/stage-A /sys/fs/cgroup/stage-B\n/bin/busybox mkfifo /run/release-A /run/release-B\n'
        events = ['sched/sched_process_fork', 'sched/sched_process_exit', 'workqueue/workqueue_queue_work',
                  'workqueue/workqueue_execute_start', 'workqueue/workqueue_execute_end', 'timer/hrtimer_start',
                  'timer/hrtimer_expire_entry', 'timer/hrtimer_expire_exit', 'timer/hrtimer_cancel', 'bpf_trace/bpf_trace_printk']
        setup += capture_start(events, buffer_kb=32768, stream_prefix='witness', parallel=True)
        setup += trace_stats('before')
    setup += 'echo CASE_REALTIME_START > /dev/console\ncat /proc/uptime > /output/time-zero\nset +e\n'
    setup += '/usr/bin/python3.12 /switchpause-guest.py run '+a.image+' > /output/driver.stdout 2> /output/driver.stderr\necho $? > /output/driver.rc\n'
    if a.image == 'native-component':
        setup += capture_end('witness', streamed=True, parallel=True) + trace_stats('after')
    setup += '/bin/sh /check.sh check\n/bin/busybox dmesg > /output/kernel.log\n/bin/busybox df -k /data /output > /output/filesystems.txt\n'
    setup += 'echo CASE_REALTIME_END > /dev/console\n'
    setup += rd[3].splitlines()[0]+'\n'+ng[3].splitlines()[0].replace('/tmp/nginx','/data/nginx')+'\n'+shutdown+'\n'
    setup += 'exit "$(cat /output/driver.rc)"\n'
    return setup


def trace_stats(moment):
    return ('for cpu in /sys/kernel/tracing/per_cpu/cpu*; do\n'
            ' name=${cpu##*/}\n mkdir -p /output/trace-stats/'+moment+'/$name\n'
            ' cat "$cpu/stats" > /output/trace-stats/'+moment+'/$name/stats\ndone\n')


def prepare(cfg, image):
    tree = Path(cfg['tree'])
    out = Path(cfg['raw']) / 'cohort' / image
    out.mkdir(parents=True, exist_ok=True)
    package = Path(cfg['component']) / 'package'
    a = SimpleNamespace(tree=tree, out=out, package=package,
        dependency=tree/'raw/case4-map-create-register-abi-20261123/native' if image == 'native-component' else None,
        disk=tree/'inputs/workloads/compilation/workload-data.ext4', applications=Path(cfg['applications']),
        seconds=cfg['measurement_seconds'], image=image)
    # The retained full component has already passed the source producer. No
    # entry subset or new live-entry filter is applied in this observation.
    shared.live_package = lambda args: package_files(args.package)
    shared.guest_script = guest_script
    files, script = shared.prepare(a)
    binaries = Path(cfg['applications'])/'_build'
    files.update({'usr/local/bin/redis-benchmark':binaries/'redis-7.2.5/src/redis-benchmark-switchpause',
                  'usr/local/bin/wrk':binaries/'wrk-4.2.0/wrk-switchpause',
                  'switchpause-guest.py':HERE/'guest.py', 'switchpause-config.json':HERE/'config.json',
                  'check.sh':out/'check.sh',
                  'hold.sh':ROOT/'experiments/usecases/component-composition/high-frequency-20261123/hold.sh',
                  'usr/local/bin/trace-drain':shared.HOME/'llvm-bpf/bin/trace-drain'})
    (out/'check.sh').write_text(shared.CHECK)
    pair = json.loads((tree/'raw/m10-high-frequency-will-20261124/pair.json').read_text())
    for label, version in pair['versions'].items():
        for name, source in json.loads(Path(version['packages']['native']).read_text()).items():
            files[label+'/'+name] = Path(source)
    runtime = out/'runtime'
    runtime.mkdir(exist_ok=True)
    for destination in ('usr/local/bin/image-link', 'libcomponent.so', 'usr/local/bin/bpftool', 'usr/local/bin/trace-drain'):
        pinned = runtime / Path(destination).name
        shutil.copy2(files[destination], pinned)
        files[destination] = pinned
    for path in files.values():
        Path(path).stat()
    shared.base.subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (out/'launch-prepared.sh').write_text(script)
    write(out/'files.json', {name:str(path) for name,path in files.items()})
    sizes = {'fair':static_sizes(package)}
    for label, version in pair['versions'].items():
        sizes['m10-'+label] = static_sizes(Path(version['packages']['native']).parent)
    if a.dependency:
        sizes['map-create'] = static_sizes(a.dependency)
    write(out/'component-sizes.json', sizes)
    return a, files, script


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--summarize', action='store_true')
    args = parser.parse_args()
    cfg = json.loads((HERE/'config.json').read_text())
    if args.summarize:
        subprocess.run([sys.executable, str(HERE/'summarize.py')], check=True)
        return
    records = []
    for image in ('native', 'native-component'):
        a, files, script = prepare(cfg, image)
        record = dict(image=image, files=len(files), shell_rc=0, vcpus=4, memory_mib=6144,
                      seconds=a.seconds, out=str(a.out), guest=not args.prepare_only)
        records.append(record)
        if not args.prepare_only:
            try:
                extra = [item.replace('readonly=on','snapshot=on') for item in shared.disk_args(a.disk)]
                shared.execute(a.tree, a.out, 'native', dict(host_cpus=[0,1,2,3], threads=4,
                    guest_memory_mib=6144, extra_qemu_args=extra), a.seconds, files, script,
                    sampled=False, timeout_seconds=2400)
                record['execute_returned'] = True
            except Exception as error:
                record['execute_returned'] = False
                record['exception'] = dict(type=type(error).__name__, message=str(error))
            write(a.out/'execution.json', record)
        print(json.dumps(record), flush=True)
    root = Path(cfg['raw'])
    if args.prepare_only:
        write(root/('host-prepare-'+str(time.time_ns())+'.json'), records)
    write(root/('host-prepare.json' if args.prepare_only else 'execution.json'), records)
    if not args.prepare_only:
        subprocess.run([sys.executable, str(HERE/'summarize.py')], check=True)
        if any(not row.get('execute_returned') for row in records):
            raise SystemExit(1)
        if any(shared.pg.read(Path(row['out'])/'run', 'driver.rc').strip() != '0' for row in records):
            raise SystemExit(1)


if __name__ == '__main__':
    main()
