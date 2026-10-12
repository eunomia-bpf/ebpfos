"""Separate native/BPF KVM guests for compiler fixtures; no Linux credit."""
import base64
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from kvm_guest import GuestProcess


def run_guest(root, out, build, image, mode, program, counts, commands):
    fs = build / ('rootfs-' + mode)
    for directory in ('bin', 'dev', 'proc', 'sys'):
        (fs / directory).mkdir(parents=True, exist_ok=True)
    shutil.copy2('/bin/busybox', fs / 'bin/busybox')
    shutil.copy2(build / ('oracle' if mode == 'native' else 'runner'), fs / 'run')
    if mode == 'bpf':
        shutil.copy2(build / 'closure.o', fs / 'closure.o')
    invocation = '/run' if mode == 'native' else '/run ' + program + ' ' + ' '.join(map(str, counts)) + ' --state'
    (fs / 'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo V_CPUS=$(/bin/busybox nproc)
''' + invocation + '''
status=$?
if [ -f /verifier.log ]; then
  echo VERIFIER_GZIP_BASE64_BEGIN
  /bin/busybox gzip -c /verifier.log | /bin/busybox base64
  echo VERIFIER_GZIP_BASE64_END
fi
echo V_CLOSURE_RC=$status
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''')
    (fs / 'init').chmod(0o755)
    with (build / (mode + '-initramfs.gz')).open('wb') as archive:
        listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
        packed = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
            cwd=fs, input=listing, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        subprocess.run(['gzip', '-1'], input=packed.stdout, stdout=archive, check=True)
    argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4', '-m', '1024',
        '-kernel', image, '-initrd', build / (mode + '-initramfs.gz'),
        '-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init', '-nographic', '-no-reboot']))
    entry = {'label': mode + '-kvm', 'argv': argv}
    commands.append(entry)
    (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    log_path = out / (mode + '-kvm.log')
    completed = False
    with log_path.open('w') as log:
        process = GuestProcess(argv, timeout=180, cwd=root, stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 180
        try:
            while process.poll() is None and time.monotonic() < deadline:
                if 'V_CLOSURE_RC=' in log_path.read_text():
                    completed = True
                    break
                time.sleep(0.2)
        finally:
            process.shutdown()
    output = log_path.read_text()
    completed = 'V_CLOSURE_RC=' in output
    entry.update({'returncode': process.returncode,
                  'host_stopped_after_marker': completed and process.host_reclaimed,
                  'host_reclaimed': process.host_reclaimed})
    (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    if mode == 'bpf' and 'VERIFIER_GZIP_BASE64_BEGIN' in output:
        encoded = output.split('VERIFIER_GZIP_BASE64_BEGIN', 1)[1].split('VERIFIER_GZIP_BASE64_END', 1)[0]
        (out / 'stock-verifier.log').write_bytes(gzip.decompress(base64.b64decode(encoded)))
    if not completed or 'V_CPUS=4' not in output or 'V_CLOSURE_RC=0' not in output:
        raise RuntimeError(mode + ' guest did not complete successfully')
    return [line.strip() for line in output.splitlines() if line.startswith(('CASE ', 'STATE '))]
