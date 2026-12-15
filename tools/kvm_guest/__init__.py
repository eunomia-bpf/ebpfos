#!/usr/bin/env python3
"""Own a Linux test guest and stop it after console inactivity."""
import argparse
import base64
import gzip
import io
import json
import re
import shlex
import shutil
import tarfile
import time
import ctypes
import math
import os
from pathlib import Path
import signal
import selectors
import subprocess
import sys


def write_case_arguments(config, case, arguments):
    """Write one launcher's argument entry using the shared guest-config format."""
    config = Path(config)
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({str(case): list(arguments)}, indent=2) + '\n')
    return config


def case_arguments(config, case):
    """Read guest arguments by node ID, then test file, then case directory."""
    if config is None:
        return None
    filename, separator, node = str(case).partition('::')
    path = Path(filename)
    if path.is_absolute():
        path = path.relative_to(Path(__file__).resolve().parents[2])
    filename = path.as_posix()
    key = filename + separator + node
    cases = json.loads(Path(config).read_text())
    return cases.get(key, cases.get(filename, cases.get(path.parent.as_posix())))


def case_option(request, option, *, default=None, type=None, flag=False):
    """Read one declared option from the shared case config.

    Other options may belong to another fixture or control in the same file.
    This selects input data; it never starts or prepares a guest.
    """
    parser = argparse.ArgumentParser(add_help=False)
    if flag:
        parser.add_argument(option, action='store_true', default=default or False)
    else:
        parser.add_argument(option, type=type, default=default)
    options, _ = parser.parse_known_args(case_arguments(
        request.config.getoption('--guest-config'), request.node.nodeid) or [])
    return vars(options)[option.removeprefix('--').replace('-', '_')]


def vm_overrides(request, *, default_image=None):
    """Resolve optional guest inputs before changing into the example directory."""
    args = []
    image = request.config.getoption('--kernel-image')
    if image:
        args.extend(['--kernel-image', str(image.resolve())])
    elif default_image:
        args.extend(['--image', default_image])
    library = case_option(request, '--library', type=Path)
    if library:
        args.extend(['--library', str(library.resolve())])
    return args


def owned_exec(parent, argv, *, direct=False, idle=None, export_transport='ram'):
    original = os.getppid()
    if original == 1 or (parent and original != parent):
        raise RuntimeError('guest controller exited before launcher startup')
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:  # PR_SET_PDEATHSIG
        raise OSError(ctypes.get_errno(), 'PR_SET_PDEATHSIG')
    if os.getppid() != original:
        raise RuntimeError('guest controller exited while establishing ownership')
    if idle is not None:
        raise SystemExit(console_watch(argv, idle, owner=parent, export_transport=export_transport))
    if not direct and Path(argv[0]).name == 'qemu-system-x86_64':
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        if __package__:
            from .memory import prepare, supervise
        else:
            from memory import prepare, supervise
        prepared=prepare(argv, transport=export_transport)
        if prepared is not None:
            raise SystemExit(supervise(prepared))
    os.execvp(argv[0], argv)


def console_watch(argv, seconds, owner=None, *, export_transport='ram'):
    """Forward every console byte; only silence consumes the time allowance.

    The owner is checked on every poll, not only through the parent-death
    signal: a queue kill or an owner crash that leaves a link of the launcher
    chain behind must still end this guest, and the signal alone is cleared
    whenever a link forks (1075, 1141 and 1208 left 6 GiB guests for up to
    forty minutes after their owner ended).
    """
    launcher = [sys.executable, str(Path(__file__).resolve()),
                '--export-transport', export_transport, '--owned-exec', str(os.getpid())]
    child = subprocess.Popen([*launcher, *argv], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
    last_output = time.monotonic()
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(child.stdout, selectors.EVENT_READ)
            while child.poll() is None or selector.get_map():
                ready = selector.select(min(.5, max(0, seconds - (time.monotonic() - last_output))))
                for key, _ in ready:
                    data = os.read(key.fd, 65536)
                    if not data:
                        selector.unregister(key.fileobj)
                        continue
                    last_output = time.monotonic()
                    sys.stdout.buffer.write(data)
                    sys.stdout.buffer.flush()
                if child.poll() is None and owner is not None and not Path(f'/proc/{owner}').exists():
                    # The owner ended and no link of the chain noticed. Stop the
                    # guest with it rather than hold its memory until silence.
                    print(f'guest owner {owner} ended', file=sys.stderr, flush=True)
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill(); child.wait()
                    return 137
                if child.poll() is None and time.monotonic() - last_output >= seconds:
                    print(f'guest console inactive for {seconds:g}s', file=sys.stderr, flush=True)
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill(); child.wait()
                    return 124
        code = child.wait()
        return 128 - code if code < 0 else code
    finally:
        child.stdout.close()
        if child.poll() is None:
            child.kill(); child.wait()


def available_memory_gib():
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'):return int(line.split()[1])//(1024*1024)
    raise RuntimeError('MemAvailable is unavailable')


def _sample_vcpus(task, samples):
    """Read the last host CPU of each KVM thread visible during this poll."""
    now = time.monotonic_ns()
    for thread in (task/'task').iterdir():
        try:
            stat = (thread/'stat').read_bytes()
        except OSError:
            continue  # Thread exited or its statistics are unavailable.
        match = re.match(rb'([0-9]+) \(CPU ([0-9]+)/KVM\) ', stat)
        if match:
            # Fields after comm start at 3 (state). Processor is field 39.
            fields = stat[match.end():].split()
            if len(fields) > 36 and fields[36].isdigit():
                samples.append(dict(monotonic_ns=now, tid=int(match[1]),
                                    vcpu=int(match[2]), host_cpu=int(fields[36])))


class GuestProcess(subprocess.Popen):
    """Popen-compatible guest with an independent console inactivity timeout."""

    def __init__(self, argv, *, timeout, export_transport='ram', **kwargs):
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('guest timeout must be positive and finite')
        command = [sys.executable, str(Path(__file__).resolve()),
                   '--export-transport', export_transport, '--idle-timeout',
                   str(timeout), str(os.getpid()), *map(str, argv)]
        self.host_reclaimed = False
        self._peak_rss_kib = None
        super().__init__(command, start_new_session=True, **kwargs)

    def sample_rss(self, vcpu_samples=None):
        """Track the guest's whole process group, not just the wrapper.

        QEMU is the wrapper's child, so the group's resident set is the sum
        over the group; that is the figure the container has to hold.
        """
        if self.poll() is not None:
            return self._peak_rss_kib
        total = 0
        for task in Path('/proc').iterdir():
            if not task.name.isdigit():
                continue
            try:
                if os.getsid(int(task.name)) != self.pid:
                    continue
                for line in (task/'status').read_text().splitlines():
                    if line.startswith('VmRSS:'):
                        total += int(line.split()[1])
                        break
                if vcpu_samples is not None:
                    _sample_vcpus(task, vcpu_samples)
            except (OSError, ProcessLookupError):
                continue
        if total and (self._peak_rss_kib is None or total > self._peak_rss_kib):
            self._peak_rss_kib = total
        return self._peak_rss_kib

    def peak_rss_kib(self):
        return self._peak_rss_kib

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



def available_memory_mib():
    """MemAvailable in MiB, or None when the kernel does not report it."""
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'):
                return int(line.split()[1]) // 1024
    except OSError:
        return None
    return None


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


def guest_export(directory='/output',archive='/tmp/rt-component-output.tar.gz',*,transport='serial'):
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
    if transport=='serial':return prefix+serial
    return prefix+(serial if transport=='compare' else '')+ram_export(
        archive, None if transport=='compare' else 'RT_COMPONENT_RESULTS')


def retire_launch_payload(staging):
    """Retire regenerable launch copies after raw captures are retained outside."""
    shutil.rmtree(staging)


def guest(work,out,image,files,launch,label,*,memory_mib=2048,extra_qemu_args=(),kernel_args="",timeout_seconds=600,retire_staging=False,on_serial=None,require_tsc=True,cpus=4,staging_root=None,export_transport=None,function_events=None,rootfs=None,reserve_mib=12*1024,interactive=False,record_placement=False):
    from tools.eval.function_table import observe
    from tools.kvm_guest.command import qemu_command
    observe('guest', journal=function_events, image=str(image), raw=str(out), label=label,
            input_use='retained' if Path(image).is_file() else 'unrecorded')
    # The launch payload (initramfs, cpio listing, export helper) is rebuildable
    # scratch, 60 MB and more per guest. Under raw it duplicates the inputs once
    # per batch: 1,148 folders and 32 GB in one live run. A caller that keeps
    # raw for receipts passes a scratch root; only the receipts stay in out.
    staging=(Path(staging_root) if staging_root else work)/(label+'-guest')
    if (staging/'fs').exists():
        # A failed launch keeps its original payload and transcript. Reuse
        # the caller's stable launch path only after preserving that attempt.
        staging.rename(staging.parent/(label+'-guest-failed-'+str(time.time_ns())))
    fs=staging/'fs';fs.mkdir(parents=True)
    if rootfs is not None:
        with tarfile.open(rootfs) as payload:
            payload.extractall(fs, filter='data')
    for name in ['bin','dev','proc','sys','output','trace','tmp']:(fs/name).mkdir(exist_ok=True)
    if not (fs/'bin/busybox').exists():
        shutil.copyfile('/bin/busybox',fs/'bin/busybox')
    (fs/'bin/busybox').chmod(0o755)
    for name, source in files.items():
        target = fs/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        target.chmod(0o755)
    input_args = list(map(str, extra_qemu_args))
    if record_placement:
        input_args.extend(['-name', 'guest,debug-threads=on'])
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
'''+clock_wait+'''
/bin/busybox cat /proc/cmdline > /output/cmdline
/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-before
'''+controller+'''
/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after
/bin/busybox dmesg > /output/kernel.log
/bin/busybox cat /proc/cpuinfo > /output/cpuinfo
/bin/busybox cat /proc/version > /output/version
'''+guest_export(transport='serial' if export_transport is None else export_transport)+'''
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
    args=qemu_command(image,initrd,'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init rootfstype=ramfs'+(' '+kernel_args if kernel_args else ''),
        options=('-enable-kvm','-cpu','host','-smp',str(cpus),'-m',str(memory_mib)),extra_qemu_args=input_args)
    packed(out/(label+'-command.json.gz'),json.dumps(dict(argv=args,image=str(image.resolve()))).encode())
    # Bound this guest against what is actually free. The queue checks memory
    # only when a job starts, so several 8 GiB guests can otherwise overlap
    # and OOM the container (five times so far). Reserve 12 GB for everything
    # else, wait until the guest fits, then record what it reached.
    guest_mib = memory_mib + 1024          # QEMU overhead beside the RAM
    for attempt in range(360):
        free_mib = available_memory_mib()
        if free_mib is None or free_mib - reserve_mib >= guest_mib:
            break
        if reserve_mib == 0:
            raise RuntimeError('available memory is insufficient for this guest')
        time.sleep(10)
    admission = dict(free_mib_before=available_memory_mib(), reserve_mib=reserve_mib,
                     guest_mib=guest_mib, waited_seconds=attempt * 10)
    vcpu_samples = [] if record_placement else None
    serial=fs.parent/'serial.log'
    with serial.open('wb') as stream:
        process=GuestProcess(args,timeout=timeout_seconds,export_transport='ram' if export_transport is None else export_transport,stdout=stream,stderr=subprocess.STDOUT,stdin=None if interactive else subprocess.PIPE if on_serial else None);serial_offset=0
        try:
            while process.poll() is None:
                with serial.open('rb') as source:
                    if on_serial:
                        source.seek(serial_offset);new=source.read();serial_offset=source.tell()
                    source.seek(max(0,serial.stat().st_size-8192));tail=source.read()
                process.sample_rss(vcpu_samples)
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
    # What the guest actually reached, beside what was free when it started.
    # QEMU allocates guest RAM lazily, so the observed RSS understates what a
    # guest can hold; both figures are recorded and the configured size is
    # what the admission guard reserves.
    if record_placement:
        packed(out/(label+'-placement.json.gz'), json.dumps(vcpu_samples).encode())
    admission['peak_rss_kib'] = process.peak_rss_kib()
    admission['configured_ram_mib'] = memory_mib
    packed(out/(label+'-memory.json.gz'), json.dumps(admission).encode())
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
    if retire_staging and staging_root:
        # Scratch launch payload: the initramfs, the fast copy the export
        # channel appends to, the cpio listing and the export helper are all
        # rebuilt by the next guest. The receipts are in out, and out is not
        # under the staging root, so nothing a reader needs is removed.
        retire_launch_payload(staging)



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
    from tools.eval.function_table import event_journal, journal_events
    journal = event_journal()
    start=time.monotonic()
    def execute(arm):
        began=time.monotonic()
        try:
            with journal_events(journal):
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
        memory_mib=args.memory_mib, timeout_seconds=180, retire_staging=True,
        kernel_args=config.get('kernel_args', ''),
        export_transport=config.get('export_transport') or None)
    code = int(gzip.decompress((out / 'guest/launch.rc.gz').read_bytes()))
    print(json.dumps(dict(kvm_runs=1, command_exit=code)))
    if code:
        raise SystemExit(code)



def cli():
    arguments = sys.argv[1:]
    transport = 'ram'
    if arguments[:1] == ['--export-transport']:
        transport = arguments[1]
        arguments = arguments[2:]
    if len(arguments) >= 3 and arguments[0] in ('--timeout', '--idle-timeout'):
        seconds = float(arguments[1])
        if not math.isfinite(seconds) or seconds <= 0:
            raise SystemExit('guest timeout must be positive and finite')
        explicit = arguments[0] == '--idle-timeout'
        owned_exec(int(arguments[2]) if explicit else os.getppid(),
                   arguments[3:] if explicit else arguments[2:], idle=seconds,
                   export_transport=transport)
    elif len(arguments) >= 3 and arguments[0] in ('--owned-exec','--owned-exec-direct'):
        owned_exec(int(arguments[1]), arguments[2:],direct=arguments[0]=='--owned-exec-direct',
                   export_transport=transport)
    elif '--config' in sys.argv or sys.argv[1:] in (['--help'], ['-h']):
        main()
    else:
        raise SystemExit('usage: kvm_guest.py --timeout SECONDS COMMAND [ARG ...]')


if __name__ == '__main__':
    cli()
