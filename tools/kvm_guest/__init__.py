#!/usr/bin/env python3
"""Bound a Linux test guest independently of its Python controller.

Both GNU timeout and the guest set PR_SET_PDEATHSIG before exec. No Python
preexec_fn runs in a forked, possibly threaded controller. A private session
lets ordinary controller cleanup signal the whole timeout/guest group.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import io
import json
import shlex
import shutil
import tarfile
import time
import ctypes
import math
import re
import os
from pathlib import Path
import signal
import subprocess
import sys


def owned_exec(parent, argv, *, direct=False):
    original = os.getppid()
    if original == 1 or (parent and original != parent):
        raise RuntimeError('guest controller exited before launcher startup')
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:  # PR_SET_PDEATHSIG
        raise OSError(ctypes.get_errno(), 'PR_SET_PDEATHSIG')
    # This launcher is read afresh even by already-running controllers.
    if needs_guest_memory(argv):
        wait_for_guest_memory(argv=argv)
    if os.getppid() != original:
        raise RuntimeError('guest controller exited while establishing ownership')
    if not direct and Path(argv[0]).name == 'qemu-system-x86_64':
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        if __package__:
            from .memory import prepare, supervise
        else:
            from memory import prepare, supervise
        prepared=prepare(argv, transport=os.environ.get('KVM_EXPORT_TRANSPORT', 'ram'))
        if prepared is not None:
            raise SystemExit(supervise(prepared))
    os.execvp(argv[0], argv)


def available_memory_gib():
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'):return int(line.split()[1])//(1024*1024)
    raise RuntimeError('MemAvailable is unavailable')


def needs_guest_memory(argv):
    # The outer launcher wraps timeout and another launcher. Ordinary host
    # lifecycle controls do not allocate guest RAM or need the KVM budget.
    return any(Path(arg).name == 'qemu-system-x86_64' for arg in argv)


def wait_for_guest_memory(label='KVM start', *, argv=(), minimum=6):
    arguments = list(map(str, argv))
    qemu = next((index for index, arg in enumerate(arguments)
                 if Path(arg).name == 'qemu-system-x86_64'), None)
    if qemu is not None:
        options = arguments[qemu+1:]
        memory = None
        for index, option in enumerate(options):
            if option == '-m' and index+1 < len(options): memory = options[index+1]
            elif option.startswith('-m='): memory = option[3:]
        if memory is not None:
            fields = memory.split(',')
            size = next((field[5:] for field in fields if field.startswith('size=')), fields[0])
            parsed = re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)([BKMGTPE]?)', size, re.I)
            if parsed:
                unit = (parsed[2] or 'M').upper()
                if float(parsed[1]) * 1024**'BKMGTPE'.index(unit) > 8*1024**3:
                    minimum = max(minimum, 12)
    while (available:=available_memory_gib())<minimum:
        print(f'{label} waiting: {available} GiB available; repository minimum is {minimum}',flush=True)
        time.sleep(10)


class GuestProcess(subprocess.Popen):
    """Popen-compatible guest with a required, independent wall timeout."""

    def __init__(self, argv, *, timeout, **kwargs):
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('guest timeout must be positive and finite')
        if needs_guest_memory(argv):
            wait_for_guest_memory(argv=argv)
        launcher = [sys.executable, str(Path(__file__).resolve()), '--owned-exec']
        command = [*launcher, str(os.getpid()), 'timeout', '--signal=TERM',
                   '--kill-after=5s', f'{timeout}s', *launcher, '0',
                   *map(str, argv)]
        self.host_reclaimed = False
        super().__init__(command, start_new_session=True, **kwargs)

    def _signal_group(self, sig):
        if self.poll() is None:
            try:
                os.killpg(self.pid, sig)
            except ProcessLookupError:
                pass

    def terminate(self):
        self._signal_group(signal.SIGTERM)

    def kill(self):
        self._signal_group(signal.SIGKILL)

    def shutdown(self, grace=5):
        """Allow guest power-off, then reclaim images that only halt."""
        try:
            return self.wait(timeout=grace)
        except subprocess.TimeoutExpired:
            self.host_reclaimed = True
            self.terminate()
            try:
                return self.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.kill()
                return self.wait()



def packed(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))

def write_serial_artifact(stream,payload,*,binary=False):
    """Send a control-plane artifact; binary needs -monitor none -serial stdio."""
    framed=('WK_OBJECT '+str(len(payload))+'\n').encode()+(payload if binary else payload.hex().encode())+b'\n'
    remaining=memoryview(framed)
    while remaining:
        written=stream.write(remaining)
        if not written:raise OSError('Incomplete artifact delivery')
        remaining=remaining[written:]
    stream.flush()


def isolated_launch(script,status='/output/launch.rc'):
    """Keep a command's exit/errexit/exec out of PID1, then export its failure."""
    target=shlex.quote(str(status))
    return '(\n'+script+'\n)\nrt_launch_result=$?\n'+f'''if [ "$rt_launch_result" -ne 0 ] || [ ! -f {target} ]; then
 /bin/busybox echo "$rt_launch_result" > {target}
fi
'''


def guest_export(directory='/output',archive='/tmp/rt-component-output.tar.gz'):
    """Keep archiver diagnostics outside the evidence frame.

    The fresh QEMU launcher replaces this legacy framing with RAM export,
    including for controllers that imported this function before the change.
    """
    target=shlex.quote(str(archive));errors=shlex.quote(str(archive)+'.stderr')
    prefix=f'''(
 set -o pipefail
 /bin/busybox tar -cf - -C {shlex.quote(str(directory))} . 2>{errors} | /bin/busybox gzip -c > {target}
)
rt_archive_result=$?
/bin/busybox cat {errors}
if [ "$rt_archive_result" -ne 0 ]; then
 echo RT_COMPONENT_ARCHIVE_ERROR "$rt_archive_result"
fi
'''
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    if __package__:
        from .memory import ram_export, serial_export
    else:
        from memory import ram_export, serial_export
    serial=serial_export(archive)
    transport=os.environ.get('KVM_EXPORT_TRANSPORT','serial')
    if transport=='serial':return prefix+serial
    return prefix+(serial if transport=='compare' else '')+ram_export(
        archive, None if transport=='compare' else 'RT_COMPONENT_RESULTS')


def stage_inputs(fs, files, *, block=False, qemu_args=()):
    """Stage all files in the rootfs or on a read-only virtio disk."""
    fs = Path(fs)
    args = list(qemu_args)
    if not block:
        for name, source in files.items():
            (fs/name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, fs/name)
            (fs/name).chmod(0o755)
        return '', args
    archive = fs.parent/'inputs.tar'
    with tarfile.open(archive, 'w', dereference=True) as output:
        for name, source in files.items():
            info = output.gettarinfo(str(source), arcname=name)
            info.mode = 0o755
            with Path(source).open('rb') as stream:
                output.addfile(info, stream)
    # Locate this disk by its virtio serial; Linux assigns device names.
    script = r'''rt_input_device=
for rt_input_block in /sys/class/block/*; do
 [ -r "$rt_input_block/serial" ] || continue
 read -r rt_input_serial < "$rt_input_block/serial"
 if [ "$rt_input_serial" = ebpfos-inputs ]; then
  rt_input_device=/dev/${rt_input_block##*/}
  break
 fi
done
if [ -z "$rt_input_device" ]; then
 echo "guest input disk is unavailable"
 /bin/busybox poweroff -f
 exit 1
fi
# Extraction retains the payload in ramfs; buffered reads also retain the
# whole input disk in guest cache. Stream direct I/O instead of duplicating it.
rt_input_block_size=$(/bin/busybox blockdev --getbsz "$rt_input_device")
# BusyBox aligns its buffer only for reads at least one native page long.
# Read this guest's AT_PAGESZ rather than assuming the host's page size.
rt_input_page_size=$(
 /bin/busybox od -An -t u8 -w16 /proc/self/auxv |
 while read -r rt_aux_key rt_aux_value; do
  if [ "$rt_aux_key" = 6 ]; then echo "$rt_aux_value"; break; fi
 done
)
rt_input_block_size=$(( (rt_input_page_size + rt_input_block_size - 1) / rt_input_block_size * rt_input_block_size ))
if ! (
 set -o pipefail
 /bin/busybox dd if="$rt_input_device" iflag=direct bs="$rt_input_block_size" |
 (
  /bin/busybox tar -xf - -C /
  rt_input_extract_status=$?
  # Consume archive padding so normal tar EOF cannot give dd a SIGPIPE.
  /bin/busybox cat > /dev/null
  exit "$rt_input_extract_status"
 )
); then
 echo "guest input archive extraction failed"
 /bin/busybox poweroff -f
 exit 1
fi
'''
    drive = {'driver': 'raw', 'node-name': 'ebpfos-inputs', 'read-only': True,
             'file': {'driver': 'file', 'filename': str(archive), 'read-only': True}}
    # QEMU instantiates explicit devices before implicit -drive devices.
    # Reify the existing virtio drives after the original explicit devices,
    # then append our input disk, preserving the workload's Linux disk names.
    devices = []
    for index, argument in enumerate(args[:-1]):
        if argument != '-drive':
            continue
        options = args[index+1].replace(',,', '\0').split(',')
        if 'if=virtio' not in options:
            continue
        options[options.index('if=virtio')] = 'if=none'
        identity = next((item[3:] for item in options if item.startswith('id=')), None)
        if identity is None:
            identity = 'ebpfos-workload-drive-'+str(index)
            options.append('id='+identity)
        args[index+1] = ','.join(options).replace('\0', ',,')
        devices.extend(['-device', 'virtio-blk-pci,drive='+identity])
    return script, [*args, *devices, '-blockdev', json.dumps(drive), '-device',
                    'virtio-blk-pci,drive=ebpfos-inputs,serial=ebpfos-inputs']


def guest(work,out,image,files,launch,label,*,memory_mib=2048,extra_qemu_args=(),kernel_args="",timeout_seconds=1800,retire_staging=False,on_serial=None,require_tsc=True,cpus=4,block_inputs=False):
    from tools.eval.function_table import observe
    from tools.kvm_guest.command import qemu_command
    observe('guest', image=str(image), raw=str(out), label=label,
            input_use='retained' if Path(image).is_file() else 'unrecorded')
    fs=work/(label+'-guest/fs');fs.mkdir(parents=True)
    for name in ['bin','dev','proc','sys','output','trace','tmp']:(fs/name).mkdir()
    shutil.copyfile('/bin/busybox',fs/'bin/busybox');(fs/'bin/busybox').chmod(0o755)
    input_script, input_args = stage_inputs(fs, files, block=block_inputs,
                                         qemu_args=list(map(str,extra_qemu_args)))
    clock_wait = '''
# TSC calibration may still be completing when PID1 starts.
attempt=0
while [ "$attempt" -lt 60 ]; do
 current=$(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)
 [ "$current" = tsc ] && break
 attempt=$((attempt + 1))
 /bin/busybox sleep 1
done
/bin/busybox echo "$attempt" > /output/clock-wait-seconds
''' if require_tsc else '/bin/busybox echo 0 > /output/clock-wait-seconds\n'
    controller = isolated_launch(launch)
    if require_tsc:
        controller = '''current=$(/bin/busybox cat /output/clock-before)
if [ "$current" = tsc ]; then
'''+controller+'''
else
 /bin/busybox echo "controller skipped: clocksource $current" > /output/clock-not-ready
fi
'''
    (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox dmesg -n 1
'''+clock_wait+input_script+'''
/bin/busybox cat /proc/cmdline > /output/cmdline
/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-before
'''+controller+'''
/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after
/bin/busybox dmesg > /output/kernel.log
/bin/busybox cat /proc/cpuinfo > /output/cpuinfo
/bin/busybox cat /proc/version > /output/version
'''+guest_export()+'''
echo RT_COMPONENT_COMPLETE
/bin/busybox sleep 1
/bin/busybox poweroff -f
''');(fs/'init').chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    initrd=fs.parent/'initramfs.gz'
    # Stream the complete source-image payload; buffering cpio stdout duplicates
    # the whole uncompressed image before QEMU can start.
    with (fs.parent/'cpio-inputs').open('w+b') as names, (fs.parent/'cpio.stderr').open('w+b') as errors:
        names.write(listing);names.seek(0)
        with subprocess.Popen(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,
                              stdin=names,stdout=subprocess.PIPE,stderr=errors) as archive:
            with gzip.open(initrd,'wb',compresslevel=1) as stream:
                shutil.copyfileobj(archive.stdout,stream)
            if archive.wait():
                errors.seek(0)
                raise subprocess.CalledProcessError(archive.returncode,archive.args,stderr=errors.read())
    # Both arms use the same explicit clock contract. Check actual before/after
    # readbacks as well; forcing a clock is not a cross-CPU synchronization proof.
    args=qemu_command(image,initrd,'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init'+(' rootfstype=ramfs' if block_inputs else '')+(' '+kernel_args if kernel_args else ''),
        options=('-enable-kvm','-cpu','host','-smp',str(cpus),'-m',str(memory_mib)),extra_qemu_args=input_args)
    packed(out/(label+'-command.json.gz'),json.dumps(dict(argv=args,image_sha256=hashlib.sha256(image.read_bytes()).hexdigest())).encode())
    serial=fs.parent/'serial.log'
    with serial.open('wb') as stream:
        process=GuestProcess(args,timeout=timeout_seconds,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.PIPE if on_serial else None);start=time.monotonic();serial_offset=0
        try:
            while process.poll() is None and time.monotonic()-start<timeout_seconds:
                with serial.open('rb') as source:
                    if on_serial:
                        source.seek(serial_offset);new=source.read();serial_offset=source.tell()
                    source.seek(max(0,serial.stat().st_size-8192));tail=source.read()
                if on_serial and new:on_serial(process,new)
                if b'RT_COMPONENT_COMPLETE' in tail:break
                if b'Oops:' in tail or b'Kernel panic' in tail:break
                time.sleep(.5)
            process.shutdown(grace=5)
        finally:
            if process.poll() is None:process.kill();process.wait(timeout=10)
            if process.stdin:process.stdin.close()
            # Callback failure must retain the real guest transcript as well.
            packed(out/(label+'-serial.log.gz'),serial.read_bytes())
    body=serial.read_bytes();packed(out/(label+'-serial.log.gz'),body)
    if b'RT_COMPONENT_COMPLETE' not in body:raise RuntimeError(label+' guest incomplete')
    export_receipt=initrd.parent/'fast-export.json'
    if export_receipt.is_file():
        exported=json.loads(export_receipt.read_text())
        data=Path(exported['archive']).read_bytes()
        packed(out/(label+'-export.json.gz'),json.dumps(exported).encode())
    else:
        data=base64.b64decode(b''.join(body.split(b'RT_COMPONENT_RESULTS_BEGIN',1)[1].split(b'RT_COMPONENT_RESULTS_END',1)[0].split()),validate=True)
    (out/(label+'-output.tar.gz')).write_bytes(data)
    if b'\nRT_COMPONENT_ARCHIVE_ERROR 'in body:
        raise RuntimeError(label+' guest output archive failed; raw serial/archive retained')
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
        for member in archive:
            if member.isfile():packed(out/label/(member.name.removeprefix('./')+'.gz'),archive.extractfile(member).read())
    kernel=gzip.decompress((out/label/'kernel.log.gz').read_bytes())
    if b'Oops:' in kernel or b'Kernel panic' in kernel:raise RuntimeError(label+' kernel fault')
    clocks=[gzip.decompress((out/label/(name+'.gz')).read_bytes()).strip().decode() for name in ['clock-before','clock-after']]
    if require_tsc and clocks!=['tsc','tsc']:raise RuntimeError(label+' did not retain TSC: '+str(clocks))
    if retire_staging:
        # Raw serial/output receipts and original input files remain in out
        # and files. These are duplicate, rebuildable guest launch inputs.
        shutil.rmtree(fs)
        initrd.unlink()
        serial.unlink()
        if block_inputs:
            (fs.parent/'inputs.tar').unlink()



def run_test(request, tmp_path, files, command):
    """Run a pytest command through the shared guest and return its serial output."""
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or not image.is_file() or output is None:
        raise ValueError('guest tests require --kernel-image and --guest-results')
    raw = output / request.node.name.replace('[', '-').replace(']', '')
    raw.mkdir(parents=True, exist_ok=True)
    guest(tmp_path, raw, image, {'bin/'+name: source for name, source in files.items()},
          command, 'guest', memory_mib=512, cpus=1, timeout_seconds=120,
          require_tsc=False, retire_staging=True)
    text = gzip.decompress((raw/'guest-serial.log.gz').read_bytes()).decode()
    assert gzip.decompress((raw/'guest/launch.rc.gz').read_bytes()).strip() == b'0', text[-12000:]
    return text


def run_guests(arms, run, *, jobs=2, receipt):
    """Join all guests before a differential reader consumes either arm.

    Each arm owns its staging/output label. Verification and publication stay
    inside its guest; concurrency never shares a running kernel or journal.
    """
    if jobs not in (1,2,3):raise ValueError('guest jobs must be 1, 2 or 3')
    arms=list(arms)
    if len(set(arms))!=len(arms):raise ValueError('guest arm labels must be unique')
    start=time.monotonic()
    def execute(arm):
        began=time.monotonic()
        try:
            run(arm)
            return dict(arm=arm,start_seconds=began-start,
                        end_seconds=time.monotonic()-start,ok=True,error='')
        except Exception as error:
            return dict(arm=arm,start_seconds=began-start,
                        end_seconds=time.monotonic()-start,ok=False,
                        error=type(error).__name__+': '+str(error))
    from tools.common import thread_map
    with thread_map(execute, arms, jobs=jobs) as mapped:
        results=list(mapped)
    report=dict(jobs=jobs,wall_seconds=time.monotonic()-start,arms=results,
                scope='guest staging, boot, execution and export; excludes build/preparation and differential readback')
    receipt.parent.mkdir(parents=True,exist_ok=True)
    receipt.write_bytes(gzip.compress(json.dumps(report).encode()))
    failed=[row for row in results if not row['ok']]
    if failed:raise RuntimeError('guest arms failed: '+'; '.join(row['arm']+': '+row['error']for row in failed))
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'image', 'work', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--memory-mib', type=int, default=1024)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'config.json.gz').write_bytes(gzip.compress(args.config.read_bytes()))
    launch = '\n'.join(config['launch']) + '\n'
    guest(work, out, args.image.resolve(), {name: Path(path).resolve()
        for name, path in config.get('files', {}).items()}, launch, 'guest',
        memory_mib=args.memory_mib, timeout_seconds=180, retire_staging=True)
    code = int(gzip.decompress((out / 'guest/launch.rc.gz').read_bytes()))
    print(json.dumps(dict(kvm_runs=1, command_exit=code)))
    if code:
        raise SystemExit(code)



def cli():
    if len(sys.argv) >= 4 and sys.argv[1] == '--timeout':
        seconds = float(sys.argv[2])
        if not math.isfinite(seconds) or seconds <= 0:
            raise SystemExit('guest timeout must be positive and finite')
        owned_exec(os.getppid(), ['timeout', '--signal=TERM', '--kill-after=5s',
            f'{seconds}s', sys.executable, str(Path(__file__).resolve()),
            '--owned-exec', '0', *sys.argv[3:]])
    elif len(sys.argv) >= 4 and sys.argv[1] in ('--owned-exec','--owned-exec-direct'):
        owned_exec(int(sys.argv[2]), sys.argv[3:],direct=sys.argv[1]=='--owned-exec-direct')
    elif '--config' in sys.argv or sys.argv[1:] in (['--help'], ['-h']):
        main()
    else:
        raise SystemExit('usage: kvm_guest.py --timeout SECONDS COMMAND [ARG ...]')


if __name__ == '__main__':
    cli()
