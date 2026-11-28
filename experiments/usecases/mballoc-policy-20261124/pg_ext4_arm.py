"""Run the unchanged application runner with this experiment's ext4 image writable.

The opt-in lives here only. For the one boot the runner starts, the
service-data drive is attached without snapshot=on, and PostgreSQL's data
directory and WAL move onto the image: data under <arm>-rel (project 1),
WAL under <arm>-wal (project 2) through initdb -X. Each boot gets a fresh
sparse copy of the prepared image, so the host can read it afterwards.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'experiments/usecases/uc1-specialized'))
RUNNER = ROOT/'experiments/usecases/uc1-specialized/application_cases.py'
MOUNT = '/bin/busybox mount -t ext4 /dev/vda /service-data\n'


def patch(disk, arm, record, scale=None, seconds=None, scan=False, prepare=False):
    import experiments.perf.realtime.run as guest_run
    original = guest_run.execute

    def execute(tree, out, image, settings, *args, **kwargs):
        settings = dict(settings)
        snapshot = 'if=virtio,format=raw,snapshot=on,file='+str(disk)
        qemu = list(settings.get('extra_qemu_args', ()))
        if snapshot not in qemu:
            raise SystemExit('service data drive not found in the runner arguments')
        settings['extra_qemu_args'] = tuple('if=virtio,format=raw,file='+str(disk) if x == snapshot else x
                                            for x in qemu)
        args = list(args)
        files, script = dict(args[1]), args[2]
        # coordinator 2026-11-25: with --scope-from-start and a package the services script moves into a
        # guest file (scoped-services.sh); the mount is patched there.
        mount_file = None
        if MOUNT not in script:
            for name, value in files.items():
                path = Path(value) if isinstance(value, (str, Path)) else None
                if path is not None and path.is_file():
                    try:
                        if MOUNT in path.read_text():
                            mount_file = name
                            break
                    except (UnicodeDecodeError, OSError):
                        continue
            if mount_file is None:
                raise SystemExit('service data mount not found in the guest script or files')
        rel, wal = f'/service-data/{arm}-rel/data', f'/service-data/{arm}-wal/pg_wal'
        # uid/gid 1000 is the postgres account the database script creates later.
        extra = (f'/bin/busybox mkdir -p /tmp/pg {rel} {wal}\n'
                 f'/bin/busybox ln -s {rel} /tmp/pg/data\n'
                 f'/bin/busybox chown -R 1000:1000 /service-data/{arm}-rel /service-data/{arm}-wal\n')
        if mount_file is None:
            script = script.replace(MOUNT, MOUNT+extra, 1)
        else:
            copy = Path(out)/('mballoc-'+Path(mount_file).name)
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_text(Path(files[mount_file]).read_text().replace(MOUNT, MOUNT+extra, 1))
            files[mount_file] = copy
            record['mount_file'] = mount_file
        if scan:
            from experiments.perf.attribution.applications import postgres_runtime_files
            apps = ROOT.parent/'store/apps/static'
            psql = apps/'_build/postgresql-16.4/src/bin/psql/psql'
            files['usr/local/bin/psql'] = psql
            files.update(postgres_runtime_files(apps, (psql,)))
            files['mballoc-sequential-scan.sql'] = Path(__file__).with_name('sequential-scan.sql')
        if scan:
            # Scale200 initialization continues past the old small-data 300s
            # warm-ready loop (job2014). Readiness is an event; the existing
            # host serial-idle watchdog still bounds a stalled guest.
            old = 'for attempt in $($bb seq 1 6000); do'
            new = 'while [ "$ready" -eq 0 ]; do'
            if mount_file is None:
                script = script.replace(old, new, 1)
            else:
                path = Path(files[mount_file])
                path.write_text(path.read_text().replace(old, new, 1))
        patched = []
        for name, value in files.items():
            path = Path(value) if isinstance(value, (str, Path)) else None
            if path is None or not path.is_file():
                continue
            try:
                text = path.read_text()
            except (UnicodeDecodeError, OSError):
                continue
            if "initdb -" in text:
                copy = Path(out)/('mballoc-'+Path(name).name)
                copy.parent.mkdir(parents=True, exist_ok=True)
                text = text.replace("initdb -", f"initdb -X {wal} -")
                # coordinator 2026-11-25: optional larger pgbench load so relation files grow past the 16 MiB unit
                if scale:
                    if "pgbench -i -s1 " not in text:
                        raise SystemExit('pgbench -i -s1 not found in the database script')
                    text = text.replace("pgbench -i -s1 ", f"pgbench -i -s{scale} ")
                if seconds:
                    if " -c16 -j4 -T30 " not in text:
                        raise SystemExit('timed pgbench -T30 not found in the database script')
                    text = text.replace(" -c16 -j4 -T30 ", f" -c16 -j4 -T{seconds} ")
                if scan:
                    marker = 'pgbench --random-seed=42 -n -M prepared -c16 -j4 -T5 '
                    prefix = ('/bin/busybox cat /proc/meminfo > /output/database-scan-meminfo.txt\n'
                              'echo MBALLOC_SCAN_START > /dev/console\n'
                              'psql -X -v ON_ERROR_STOP=1 -h /tmp/pg/socket -U postgres -d postgres '
                              '-f /mballoc-sequential-scan.sql > /output/database-scan.txt '
                              '2>/output/database-scan.stderr\n'
                              'echo $? > /output/database-scan.rc\n'
                              'echo MBALLOC_SCAN_DONE > /dev/console\n')
                    text = text.replace(marker, prefix+marker, 1)
                copy.write_text(text)
                files[name] = copy
                patched.append(name)
        if not patched:
            raise SystemExit('no guest file runs initdb')
        record['initdb_files'] = patched
        record.update(pgbench_scale=scale or 1, pgbench_seconds=seconds or 30)
        # The host reads this real disk with debugfs after the guest. Finish
        # the existing mount after all services, before the initramfs exports
        # and powers off, so the host observes checkpointed inode metadata.
        before, ending, after = script.rpartition('exit "$status"')
        if ending:
            script = before + ('set +e\n/bin/busybox sync\n'
                '/bin/busybox umount /service-data > /output/service-data-unmount.stdout '
                '2>/output/service-data-unmount.stderr\n'
                'echo $? > /output/service-data-unmount.rc\n') + ending + after
        args[1], args[2] = files, script
        record.update(data=rel, wal=wal, qemu_drive='if=virtio,format=raw,file='+str(disk))
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out)/'mballoc-arm.json').write_text(json.dumps(record, indent=2)+'\n')
        (Path(out)/'mballoc-guest-script.sh').write_text(script)
        if prepare:
            for path in (Path(out)/'mballoc-guest-script.sh', *(Path(files[name]) for name in patched)):
                subprocess.run(['sh', '-n', str(path)], check=True)
            print(json.dumps(dict(prepared=str(out), guest=False, **record)))
            raise SystemExit(0)
        return original(tree, out, image, settings, *args, **kwargs)
    guest_run.execute = execute


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--arm', choices=('policy', 'original'), required=True)
    p.add_argument('--template', type=Path, required=True, help='prepared image from prepare-disk.sh')
    p.add_argument('--disk', type=Path, required=True, help='fresh copy for this boot')
    p.add_argument('--pgbench-scale', type=int, help='pgbench -i scale (runner default 1)')
    p.add_argument('--pgbench-seconds', type=int, help='timed pgbench window (runner default 30)')
    p.add_argument('--sequential-scan', action='store_true', help='record one PostgreSQL heap scan before warmup')
    p.add_argument('--prepare-only', action='store_true', help='prepare the same guest files without copying a disk or booting')
    p.add_argument('runner', nargs=argparse.REMAINDER, help='-- then the runner arguments')
    a = p.parse_args()
    argv = a.runner[1:] if a.runner[:1] == ['--'] else a.runner
    if a.disk.exists() and not a.prepare_only:
        raise SystemExit('disk copy exists; each boot gets a fresh copy')
    a.disk.parent.mkdir(parents=True, exist_ok=True)
    if not a.prepare_only:
        subprocess.run(['cp', '--sparse=always', str(a.template), str(a.disk)], check=True)
    argv = [*argv, '--service-data-disk', str(a.disk)]
    record = dict(arm=a.arm, template=str(a.template), disk=str(a.disk), runner=str(RUNNER), argv=argv)
    patch(a.disk, a.arm, record, a.pgbench_scale, a.pgbench_seconds, a.sequential_scan, a.prepare_only)
    spec = importlib.util.spec_from_file_location('application_cases', RUNNER)
    module = importlib.util.module_from_spec(spec)
    sys.modules['application_cases'] = module
    spec.loader.exec_module(module)
    sys.argv = [str(RUNNER), *argv]
    module.main()


if __name__ == '__main__':
    main()
