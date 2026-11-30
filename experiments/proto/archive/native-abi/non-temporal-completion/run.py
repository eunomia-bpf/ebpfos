#!/usr/bin/env python3
"""Native non-temporal completion control in a four-vCPU KVM guest; existing image in place."""
import argparse
import base64
import binascii
import csv
import gzip
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
spec = importlib.util.spec_from_file_location('px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)
HEADER_REVISION = 'b809cfaaf37b'
FIELDS = ['run', 'record', 'batch', 'mode', 'trials', 'words', 'stale_trials', 'stale_words', 'unexpected_words', 'timeouts', 'context_changes', 'cpu_errors', 'noise', 'elapsed_ns', 'bad', 'sample', 'generation', 'mask', 'v0', 'v1', 'v2', 'v3', 'v4', 'v5', 'v6', 'v7', 'failures', 'error', 'status', 'removed_notices']


def recover_archive(out):
    """Remove the observed shutdown notice, retaining original bytes and CRC."""
    text = gzip.decompress((out / 'linux-console.log.gz').read_bytes()).decode()
    chunk = text.split('LOGS_BEGIN', 1)[1].split('LOGS_END', 1)[0]
    clean, notices = re.subn(r'\[\s*\d+\.\d+\] reboot: Power down\r?\n', '', chunk)
    if not notices:
        raise ValueError('No observed shutdown notice to remove')
    decoded = base64.b64decode(re.sub(r'\s+', '', clean), validate=True)
    gzip.decompress(decoded)  # The first attempted line-drop recovery corrupted data.
    (out / 'guest-logs-recovered.tar.gz').write_bytes(decoded)
    (out / 'archive-recovery.json.gz').write_bytes(gzip.compress(
        (json.dumps({'removed_notices': notices, 'gzip_crc': 'passed'}) + '\n').encode()))


def extract(out, error):
    rows = []
    archive = out / 'guest-logs.tar.gz'
    if not archive.exists():
        archive = out / 'guest-logs-recovered.tar.gz'
    if archive.exists():
        with tarfile.open(archive) as logs:
            text = logs.extractfile('kernel.log').read().decode(errors='replace')
        for line in text.splitlines():
            match = re.search(r'PX3_NT_(BATCH|SAMPLE|RESULT) (.*)', line)
            if match:
                rows.append(dict(run=out.name, record=match[1].lower(),
                                 **dict(re.findall(r'(\w+)=([\w.-]+)', match[2]))))
    console = out / 'linux-console.log.gz'
    if console.exists():
        text = gzip.decompress(console.read_bytes()).decode(errors='replace')
        for status in re.findall(r'^PX3_EXIT=(\d+)', text, re.M):
            rows.append(dict(run=out.name, record='exit', status=status))
    if error:
        rows.append(dict(run=out.name, record='error', error=error))
    recovery = out / 'archive-recovery.json.gz'
    if recovery.exists():
        metadata = json.loads(gzip.decompress(recovery.read_bytes()))
        rows.append(dict(run=out.name, record='recovery', removed_notices=metadata['removed_notices']))
    target = HERE / 'measurements.csv'
    prior = list(csv.DictReader(target.open())) if target.exists() else []
    with target.open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows([row for row in prior if row['run'] != out.name] + rows)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--extract-only', action='store_true', help='Recover/extract an existing run without another guest')
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args()
    out, kernel = args.out.resolve(), args.kernel.resolve()
    if args.extract_only:
        prior = list(csv.DictReader((HERE / 'measurements.csv').open()))
        errors = [r['error'] for r in prior if r['run'] == out.name and r['record'] == 'error']
        recover_archive(out)
        rows = extract(out, errors[0] if errors else '')
        print(json.dumps({'run': out.name, 'rows': len(rows), 'extract_only': True}))
        return
    out.mkdir(parents=True, exist_ok=False)
    commands, error = [], ''
    try:
        with tempfile.TemporaryDirectory(prefix='build-', dir=out) as temporary:
            work = Path(temporary)

            def run(argv, log_stdout=True):
                commands.append(list(map(str, argv)))
                (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
                result = subprocess.run(commands[-1], capture_output=True, timeout=180)
                with gzip.open(out / 'build.log.gz', 'ab') as log:
                    if log_stdout:
                        log.write(result.stdout)
                    log.write(result.stderr)
                result.check_returncode()
                return result.stdout

            # Use the image revision's headers, avoiding the previously observed
            # live-header layout/race failures. Prepared binaries are read in place.
            source = work / 'source'
            source.mkdir()
            raw = run(['git', '-C', ROOT / 'kernel', 'archive', HEADER_REVISION,
                       'Makefile', 'Kbuild', 'include', 'arch/x86', 'scripts'],
                      log_stdout=False)
            (out / 'headers-and-build-source.tar.gz').write_bytes(gzip.compress(raw))
            with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
                archive.extractall(source, filter='data')
            prepared = work / 'prepared'
            prepared.mkdir()
            for entry in kernel.iterdir():
                if entry.name in ('Makefile', 'source', 'include', '.config'):
                    continue
                (prepared / entry.name).symlink_to(entry)
            shutil.copytree(kernel / 'include', prepared / 'include', symlinks=True)
            shutil.copy2(kernel / '.config', prepared / '.config')
            (prepared / 'source').symlink_to(source)
            module = work / 'module'
            module.mkdir()
            for name in ('probe.c', 'Makefile'):
                shutil.copy2(HERE / name, module / name)
            run(['make', '-s', '-C', source, 'O=' + str(prepared),
                 'M=' + str(module), '-j2', 'modules'])
            (out / 'probe.ko.gz').write_bytes(gzip.compress((module / 'probe.ko').read_bytes()))
            (out / 'probe-disassembly.log.gz').write_bytes(gzip.compress(
                run(['objdump', '-dr', module / 'probe.o'])))
            for name, path in [('config.gz', kernel / '.config'),
                               ('image-compiler.h.gz', kernel / 'include/generated/compile.h')]:
                (out / name).write_bytes(gzip.compress(path.read_bytes()))
            run(['gcc', '--version'])
            run(['qemu-system-x86_64', '--version'])
            guest.linux_guest(out, kernel / 'arch/x86/boot/bzImage',
                              {'probe.ko': module / 'probe.ko'},
                              '/bin/busybox dmesg -n 1\n'
                              '/bin/busybox insmod /probe.ko\n'
                              'run_status=$?\n/bin/busybox dmesg > /kernel.log\n'
                              '/bin/busybox test "$run_status" -eq 0 && /bin/busybox rmmod probe')
    except Exception as exception:
        error = type(exception).__name__ + ':' + str(exception)
        if isinstance(exception, binascii.Error):
            recover_archive(out)
        else:
            raise
    finally:
        rows = extract(out, error)
        summary = out / 'linux-summary.txt'
        if summary.exists():
            (out / 'linux-summary.txt.gz').write_bytes(gzip.compress(summary.read_bytes()))
            summary.unlink()
        print(json.dumps({'run': out.name, 'rows': len(rows), 'error': error}))


if __name__ == '__main__':
    main()
