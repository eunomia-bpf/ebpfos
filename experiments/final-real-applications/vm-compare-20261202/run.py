"""One alternating cohort using job 3073's application and client drivers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.eval.workloads import network as net
from tools.eval.workloads.applications import SETUP, application_files, python_runtime_files, runtime_dependencies
from tools.kvm_guest import guest
from tools.kvm_guest.memory import pin_vcpus
from tools.toolchain import HOME

HERE = Path(__file__).resolve().parent


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def arguments(config):
    return SimpleNamespace(postgres_clients=config['postgres_clients'],
        postgres_threads=config['postgres_threads'], postgres_workload=config['postgres_workload'],
        selection_cgroup=config['selection_cgroup'], workload_disk=None)


def launch(config, postgres, neighbours, warmup=True):
    a = arguments(config)
    script = net.launch().split('$bb stty -F /dev/ttyS0', 1)[0] if neighbours else SETUP+'\nbb=/bin/busybox\n'
    if postgres:
        setup = net.segment_postgres_setup(a)
        lines = setup.splitlines()
        # The Native reboot reopens the same data snapshot; no initdb or pgbench -i there.
        for index, line in enumerate(lines):
            if "su -s /bin/sh -c 'initdb" in line or line.startswith('pgbench -i '):
                marker = '/data/pg/data/PG_VERSION' if "'initdb" in line else '/data/pg/prepared'
                lines[index] = 'if [ ! -e '+marker+' ]; then '+line+'; fi'
        setup = '\n'.join(lines)+'\n'
        warm = next(line for line in setup.splitlines() if line.startswith('pgbench ') and '/output/database-warm.txt' in line)
        setup = setup.replace(warm, '$bb touch /data/pg/prepared\n$bb sync\n/usr/bin/python3.12 /vm-guest.py --service-ready\n'+(warm if warmup else ''))
        script += setup
    else:
        script += '/usr/bin/python3.12 /vm-guest.py --service-ready\n'
    script += '$bb stty -F /dev/ttyS0 -echo\n/usr/bin/python3.12 /vm-guest.py'+(' --postgres' if postgres else '')+'\n'
    if neighbours:
        script += 'snapshot after\n'+net.launch().split('snapshot after\n', 1)[1]
    return script


def payload(config, out, postgres, neighbours, publish):
    files = python_runtime_files()
    files['vm-guest.py'] = HERE/'guest.py'
    if neighbours:
        for name in ('nginx', 'redis-server', 'redis-cli'):
            files['usr/local/bin/'+name] = Path(config['applications'])/name
    if postgres:
        files.update(application_files(Path(config['applications']), ('database',), 'postgres', postgres_tools=('pg_amcheck',)))
        command = out/'pgbench-command'
        command.write_text(net.segment_database(arguments(config))[1].replace('-T330 ', '-T2147483647 '))
        files['pgbench-command'] = command
    if publish:
        files['image-link'] = HOME/'llvm-bpf/bin/image-link'
        files.update(runtime_dependencies({'image-link': files['image-link']}, ()))
        files.update({'switch/'+name: Path(path) for name, path in
                      json.loads((Path(config['package'])/'files.json').read_text()).items()})
    return files


class Boot:
    def __init__(self, config, out, size, postgres, neighbours, publish=False, enabled=False, disk=None, ports=None, cpu_offset=0, warmup=True):
        self.config, self.out, self.size = config, out, size
        self.postgres, self.neighbours, self.publish = postgres, neighbours, publish
        self.enabled, self.disk, self.ports = enabled, disk, ports
        self.cpu_offset = cpu_offset
        self.events, self.pinned, self.buffer = [], [], b''
        self.process = None
        self.out.mkdir(parents=True)
        self.script = launch(config, postgres, neighbours, warmup)
        (out/'launch.sh').write_text(self.script)
        self.files = payload(config, out, postgres, neighbours, publish)
        self.qemu_start = None

    def send(self, command):
        self.process.stdin.write((command+'\n').encode())
        self.process.stdin.flush()

    def callback(self, process, data):
        self.process = process
        if not self.pinned:
            self.pinned.extend(pin_vcpus(self.qmp, list(range(self.cpu_offset, self.cpu_offset+self.size['vcpus']))))
            write_json(self.out/'pinning.json', self.pinned)
        self.buffer += data
        while b'\n' in self.buffer:
            line, self.buffer = self.buffer.split(b'\n', 1)
            position = line.find(b'VMCOMPARE ')
            if position < 0:
                continue
            event = json.loads(line[position+len(b'VMCOMPARE '):])
            event['host_monotonic'] = time.monotonic()
            event['host_boottime'] = time.clock_gettime(time.CLOCK_BOOTTIME)
            self.events.append(event)
            write_json(self.out/'events.json', self.events)

    def wait(self, event):
        while True:
            found = next((row for row in self.events if row['event'] == event), None)
            if found:
                return found
            if self.future.done():
                self.future.result()
                raise RuntimeError(str(self.out)+': no '+event)
            time.sleep(.05)

    def run(self):
        options = []
        if self.disk:
            options += ['-drive', f'if=virtio,format=qcow2,cache=none,file={self.disk}']
        if self.neighbours:
            for side, number in [('selected', 71), ('peer', 72)]:
                forwarding = f'hostfwd=tcp:127.0.0.1:{self.ports[side]}-10.{number}.0.15:8080'
                if side == 'selected':
                    forwarding += f',hostfwd=tcp:127.0.0.1:{self.ports["redis"]}-10.71.0.15:6379'
                options += ['-netdev', f'user,id={side},net=10.{number}.0.0/24,{forwarding}',
                            '-device', f'virtio-net-pci,netdev={side},mac=52:54:00:{number}:00:01']
        with tempfile.TemporaryDirectory(prefix='vmc-', dir='/var/tmp') as scratch:
            self.qmp = Path(scratch)/'qmp'
            options += ['-qmp', f'unix:{self.qmp},server=on,wait=off']
            guest(self.out/'staging', self.out, Path(self.config['tree'])/'inputs/native.bzImage',
                  self.files, self.script, 'guest', memory_mib=self.size['memory_mib'],
                  cpus=self.size['vcpus'], kernel_args='init_on_free='+str(int(self.enabled)),
                  extra_qemu_args=options, on_serial=self.callback, timeout_seconds=180,
                  staging_root=Path(scratch), retire_staging=True)


def sample_qemus(boots, stop, path):
    ticks = os.sysconf('SC_CLK_TCK')
    with path.open('a') as output:
        while not stop.is_set():
            sampled_at = time.clock_gettime(time.CLOCK_BOOTTIME)
            sampled_monotonic = time.monotonic()
            sessions = {boot.process.pid: boot for boot in list(boots) if boot.process is not None and boot.process.poll() is None}
            for process in Path('/proc').glob('[0-9]*'):
                try:
                    boot = sessions.get(os.getsid(int(process.name)))
                    if boot is None or not (process/'exe').resolve().name.startswith('qemu-system'):
                        continue
                    status = {line.split(':', 1)[0]: line.split(':', 1)[1].strip() for line in (process/'status').read_text().splitlines()}
                    start = int((process/'stat').read_text().rsplit(')', 1)[1].split()[19])/ticks
                    boot.qemu_start = start
                    row = dict(host_monotonic=sampled_monotonic, sample_boottime=sampled_at, boot=str(boot.out), pid=int(process.name),
                               qemu_start_monotonic=start, rss_kib=int(status['VmRSS'].split()[0]),
                               high_water_kib=int(status['VmHWM'].split()[0]), loadavg=Path('/proc/loadavg').read_text().strip())
                    output.write(json.dumps(row)+'\n')
                except (OSError, KeyError, ValueError):
                    continue
            output.flush()
            stop.wait(.5)


def csv_rows(path, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def one_window(config, pool, boots, out, variant, pair, measurements):
    ports = {}
    for name in ('selected', 'peer', 'redis', 'replica'):
        port = net.free_port()
        while port in ports.values():
            port = net.free_port()
        ports[name] = port
    out.mkdir(parents=True, exist_ok=True)
    disk = out/'postgres.qcow2'
    continuing = disk.exists()
    if not continuing:
        subprocess.run(['qemu-img', 'create', '-q', '-f', 'qcow2', '-F', 'raw', '-b', config['data_disk'], str(disk)], check=True)
    def start(name, size, postgres, neighbours, **kwargs):
        boot = Boot(config, out/name, size, postgres, neighbours, disk=disk if postgres else None,
                    ports=ports if neighbours else None, **kwargs)
        boots.append(boot)
        boot.future = pool.submit(boot.run)
        return boot
    if variant == 'A':
        pg = neighbours = start('all', config['A']['all'], True, True, publish=True)
        pg.wait('ready')
        pg.send('VM_CHANGE')
        change = pg.wait('setting_ready')
        measurements.append(dict(pair=pair, variant=variant, metric='setting_change_seconds',
            value=(change['publication_monotonic_ns']-change['publication_begin_monotonic_ns'])/1e9,
            raw=str(pg.out)))
    elif continuing:
        neighbours = start('neighbours-continuation', config['B']['neighbours'], False, True, cpu_offset=4)
        pg = start('postgres-on-continuation', config['B']['postgres'], True, False, enabled=True)
        neighbours.wait('ready')
        pg.wait('ready')
        measurements.append(dict(pair=pair, variant=variant, metric='setting_change_seconds', value=None,
            raw=str(pg.out), observation='first setting-change attempt has no service-ready endpoint; continuation records boot time separately'))
    else:
        pg_off = start('postgres-off', config['B']['postgres'], True, False, warmup=False)
        neighbours = start('neighbours', config['B']['neighbours'], False, True, cpu_offset=4)
        pg_off.wait('ready')
        neighbours.wait('ready')
        reboot_begin = time.monotonic()
        pg_off.send('VM_FINISH')
        pg_off.future.result()
        pg = start('postgres-on', config['B']['postgres'], True, False, enabled=True)
        ready = pg.wait('service_ready')
        measurements.append(dict(pair=pair, variant=variant, metric='setting_change_seconds',
            value=ready['host_monotonic']-reboot_begin, raw=str(pg.out),
            begin_host_monotonic=reboot_begin, end_host_monotonic=ready['host_monotonic']))
        pg.wait('ready')
    phases, processes, state = [], [], {}
    stop = threading.Event()
    host_out = out/'clients'
    host_out.mkdir()
    started = threading.Event()
    pinned = pg.pinned+(neighbours.pinned if neighbours is not pg else [])
    observer = threading.Thread(target=net.observe_host, args=(host_out, pinned, started, stop))
    observer.start()
    def traffic():
        try:
            def begin():
                started.set()
                pg.send('VM_START')
            state['report'] = net.host_workload(host_out, ports, Path(config['applications']),
                config['segment_seconds'], processes, stop, phases, begin, measured_window=True,
                within_boot=True, switches=0)
        except Exception as error:
            state['error'] = repr(error)
    thread = threading.Thread(target=traffic)
    thread.start()
    try:
        while not any(row['event']=='window_begin' for row in pg.events):
            if not thread.is_alive():
                raise RuntimeError(state.get('error', 'client startup ended'))
            if pg.future.done():
                pg.future.result()
                raise RuntimeError('PostgreSQL guest ended before window')
            time.sleep(.01)
        begin = pg.wait('window_begin')
        phases.append(dict(phase='segment_begin', segment=0, variant=variant,
            host_monotonic=begin['host_monotonic'], guest_monotonic_ns=begin['monotonic_ns'], guest_realtime_ns=begin['realtime_ns']))
        while time.monotonic() < begin['host_monotonic']+config['segment_seconds']:
            time.sleep(.01)
        pg.send('VM_END')
        end = pg.wait('window_end')
        phases.append(dict(phase='segment_end', segment=0, variant=variant,
            host_monotonic=end['host_monotonic'], guest_monotonic_ns=end['monotonic_ns'], guest_realtime_ns=end['realtime_ns']))
        phases.append(dict(phase='upgrade_done', host_monotonic=end['host_monotonic']))
        thread.join()
    finally:
        stop.set()
        started.set()
        observer.join()
        thread.join(timeout=60)
        write_json(host_out/'client-control.json', state)
        write_json(host_out/'events.json', phases)
        for boot in {pg, neighbours}:
            if boot.process is not None and boot.process.poll() is None:
                boot.send('VM_FINISH')
        for process, log in processes:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)
            log.close()
    for boot in {pg, neighbours}:
        boot.future.result()
    if 'error' in state:
        raise RuntimeError(state['error'])
    # host_workload already parsed the HTTP/Redis samples with the original parser.
    (host_out/'guest').symlink_to(pg.out/'guest', target_is_directory=True)
    net.within_boot_guest_results(host_out, phases, include_build=False)
    with (host_out/'segments.csv').open() as stream:
        measurements.extend(dict(row, pair=pair, metric='application') for row in csv.DictReader(stream))
    write_json(out/'window.json', dict(pair=pair, variant=variant, phases=phases, clients=state, postgres_raw=str(pg.out)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, default=HERE/'config.json')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--run-commit')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.dry_run:
        for postgres, neighbours in [(True, True), (True, False), (False, True)]:
            script = launch(config, postgres, neighbours)
            subprocess.run(['/bin/busybox', 'sh', '-n'], input=script, text=True, check=True)
        with tempfile.TemporaryDirectory(prefix='vmc-plan-', dir='/var/tmp') as directory:
            mapping = payload(config, Path(directory), True, True, True)
            missing = [str(path) for path in mapping.values() if not path.is_file()]
            if missing:
                raise FileNotFoundError(str(missing))
        print(json.dumps(dict(config=config, payload_files=len(mapping), shell_variants=3, guest=False, compile=False)))
        return
    if not args.run_commit:
        parser.error('--run-commit names the pushed revision used for submission')
    subprocess.run(['taskset', '-cp', config['host_cpus'], str(os.getpid())], check=True)
    out = Path(config['raw'])
    out.mkdir(parents=True, exist_ok=True)
    write_json(out/'config.json', config)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    write_json(out/('run-'+args.run_commit[:10]+'.json'), dict(submitted_commit=args.run_commit, checkout_commit=commit, command=sys.argv, started_ns=time.time_ns()))
    boots, measurements = [], []
    previous = out/'results.csv'
    if previous.exists():
        with previous.open() as stream:
            measurements = [row for row in csv.DictReader(stream) if not row['metric'].startswith('qemu_window_')]
        initial_commit = json.loads((out/'run.json').read_text())['submitted_commit']
        for row in measurements:
            row.setdefault('run_commit', initial_commit)
    stop = threading.Event()
    sampler = threading.Thread(target=sample_qemus, args=(boots, stop, out/'qemu-rss.jsonl'))
    sampler.start()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            for pair in range(config['pairs']):
                for variant in ('A', 'B'):
                    if (out/f'{pair}-{variant}'/'window.json').exists():
                        continue
                    one_window(config, pool, boots, out/f'{pair}-{variant}', variant, pair, measurements)
                    for row in measurements:
                        row.setdefault('run_commit', args.run_commit)
                    csv_rows(out/'results.csv', measurements)
    finally:
        stop.set()
        sampler.join()
        samples = [json.loads(line) for line in (out/'qemu-rss.jsonl').read_text().splitlines()]
        for boot in boots:
            ready = next((row for row in boot.events if row['event']=='service_ready'), {})
            pair, variant = boot.out.parent.name.split('-')
            identity = dict(pair=int(pair), variant=variant, raw=str(boot.out))
            measurements.append(dict(identity, metric='boot_service_ready_seconds',
                value=ready['host_boottime']-boot.qemu_start if ready and boot.qemu_start is not None else None,
                guest_seconds=ready.get('monotonic_ns', 0)/1e9 if ready else None,
                qemu_start_boottime=boot.qemu_start, host_ready_boottime=ready.get('host_boottime')))
            values = [row['rss_kib'] for row in samples if row['boot']==str(boot.out)]
            measurements.append(dict(identity, metric='qemu_lifetime_rss_kib', value=max(values) if values else None,
                                     mean=statistics.mean(values) if values else None, samples=len(values)))
        for pair in range(config['pairs']):
            for variant in ('A', 'B'):
                window = out/f'{pair}-{variant}'/'window.json'
                if not window.exists():
                    continue
                phases = json.loads(window.read_text())['phases']
                begin, end = phases[0]['host_monotonic'], phases[1]['host_monotonic']
                selected = [row for row in samples if Path(row['boot']).parent==window.parent and begin<=row['host_monotonic']<end]
                for boot_path in sorted(set(row['boot'] for row in selected)):
                    values = [row['rss_kib'] for row in selected if row['boot']==boot_path]
                    measurements.append(dict(pair=pair, variant=variant, raw=boot_path, metric='qemu_window_rss_kib',
                        value=statistics.mean(values), peak=max(values), samples=len(values)))
                totals = {}
                for row in selected:
                    totals[row['sample_boottime']] = totals.get(row['sample_boottime'], 0)+row['rss_kib']
                values = list(totals.values())
                measurements.append(dict(pair=pair, variant=variant, metric='qemu_window_total_rss_kib',
                    value=statistics.mean(values) if values else None, peak=max(values) if values else None, samples=len(values)))
        for row in measurements:
            row.setdefault('run_commit', args.run_commit)
        csv_rows(out/'results.csv', measurements)


if __name__ == '__main__':
    main()
