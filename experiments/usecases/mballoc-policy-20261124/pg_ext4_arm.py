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


def patch(disk, arm, record):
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
        if MOUNT not in script:
            raise SystemExit('service data mount not found in the guest script')
        rel, wal = f'/service-data/{arm}-rel/data', f'/service-data/{arm}-wal/pg_wal'
        # uid/gid 1000 is the postgres account the database script creates later.
        script = script.replace(MOUNT, MOUNT+f'/bin/busybox mkdir -p /tmp/pg {rel} {wal}\n'
                                f'/bin/busybox ln -s {rel} /tmp/pg/data\n'
                                f'/bin/busybox chown -R 1000:1000 /service-data/{arm}-rel /service-data/{arm}-wal\n', 1)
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
                copy.write_text(text.replace("initdb -", f"initdb -X {wal} -"))
                files[name] = copy
                patched.append(name)
        if not patched:
            raise SystemExit('no guest file runs initdb')
        record['initdb_files'] = patched
        args[1], args[2] = files, script
        record.update(data=rel, wal=wal, qemu_drive='if=virtio,format=raw,file='+str(disk))
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out)/'mballoc-arm.json').write_text(json.dumps(record, indent=2)+'\n')
        (Path(out)/'mballoc-guest-script.sh').write_text(script)
        return original(tree, out, image, settings, *args, **kwargs)
    guest_run.execute = execute


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--arm', choices=('policy', 'original'), required=True)
    p.add_argument('--template', type=Path, required=True, help='prepared image from prepare-disk.sh')
    p.add_argument('--disk', type=Path, required=True, help='fresh copy for this boot')
    p.add_argument('runner', nargs=argparse.REMAINDER, help='-- then the runner arguments')
    a = p.parse_args()
    argv = a.runner[1:] if a.runner[:1] == ['--'] else a.runner
    if a.disk.exists():
        raise SystemExit('disk copy exists; each boot gets a fresh copy')
    a.disk.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['cp', '--sparse=always', str(a.template), str(a.disk)], check=True)
    argv = [*argv, '--service-data-disk', str(a.disk)]
    record = dict(arm=a.arm, template=str(a.template), disk=str(a.disk), runner=str(RUNNER), argv=argv)
    patch(a.disk, a.arm, record)
    spec = importlib.util.spec_from_file_location('application_cases', RUNNER)
    module = importlib.util.module_from_spec(spec)
    sys.modules['application_cases'] = module
    spec.loader.exec_module(module)
    sys.argv = [str(RUNNER), *argv]
    module.main()


if __name__ == '__main__':
    main()
