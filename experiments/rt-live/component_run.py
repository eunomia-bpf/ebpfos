#!/usr/bin/env python3
"""Owned scoped KVM transport for a complete component and separate native arm."""
import argparse,base64,gzip,hashlib,io,json,shutil,subprocess,sys,tarfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from kvm_guest import GuestProcess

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


def guest(work,out,image,files,launch,label,*,memory_mib=2048,extra_qemu_args=(),timeout_seconds=1800,retire_staging=False,on_serial=None):
    fs=work/(label+'-guest/fs');fs.mkdir(parents=True)
    for name in ['bin','dev','proc','sys','output','trace']:(fs/name).mkdir()
    shutil.copyfile('/bin/busybox',fs/'bin/busybox');(fs/'bin/busybox').chmod(0o755)
    for name,source in files.items():
        shutil.copyfile(source,fs/name);(fs/name).chmod(0o755)
    (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox dmesg -n 1
# TSC calibration may still be completing when PID1 starts.
attempt=0
while [ "$attempt" -lt 60 ]; do
 current=$(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)
 [ "$current" = tsc ] && break
 attempt=$((attempt + 1))
 /bin/busybox sleep 1
done
/bin/busybox echo "$attempt" > /output/clock-wait-seconds
/bin/busybox cat /proc/cmdline > /output/cmdline
/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-before
current=$(/bin/busybox cat /output/clock-before)
if [ "$current" = tsc ]; then
'''+launch+'''
else
 /bin/busybox echo "controller skipped: clocksource $current" > /output/clock-not-ready
fi
/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after
/bin/busybox dmesg > /output/kernel.log
/bin/busybox cat /proc/cpuinfo > /output/cpuinfo
/bin/busybox cat /proc/version > /output/version
echo RT_COMPONENT_RESULTS_BEGIN
/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64
echo RT_COMPONENT_RESULTS_END
echo RT_COMPONENT_COMPLETE
/bin/busybox sleep 1
/bin/busybox poweroff -f
''');(fs/'init').chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    archive=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,input=listing,capture_output=True,check=True)
    initrd=fs.parent/'initramfs.gz';packed(initrd,archive.stdout)
    # Both arms use the same explicit clock contract. Check actual before/after
    # readbacks as well; forcing a clock is not a cross-CPU synchronization proof.
    args=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m',str(memory_mib),'-kernel',str(image),'-initrd',str(initrd),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init','-nographic','-no-reboot']
    args.extend(map(str,extra_qemu_args))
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
    data=base64.b64decode(b''.join(body.split(b'RT_COMPONENT_RESULTS_BEGIN',1)[1].split(b'RT_COMPONENT_RESULTS_END',1)[0].split()),validate=True)
    (out/(label+'-output.tar.gz')).write_bytes(data)
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
        for member in archive:
            if member.isfile():packed(out/label/(member.name.removeprefix('./')+'.gz'),archive.extractfile(member).read())
    kernel=gzip.decompress((out/label/'kernel.log.gz').read_bytes())
    if b'Oops:' in kernel or b'Kernel panic' in kernel:raise RuntimeError(label+' kernel fault')
    clocks=[gzip.decompress((out/label/(name+'.gz')).read_bytes()).strip().decode() for name in ['clock-before','clock-after']]
    if clocks!=['tsc','tsc']:raise RuntimeError(label+' did not retain TSC: '+str(clocks))
    if retire_staging:
        # Raw serial/output receipts and original input files remain in out
        # and files. These are duplicate, rebuildable guest launch inputs.
        shutil.rmtree(fs)
        initrd.unlink()
        serial.unlink()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['work','out','image','object','loader','fields']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);work=a.work.resolve();work.mkdir(parents=True,exist_ok=True)
    files={'component.o':a.object.resolve(),'loader':a.loader.resolve(),'fields.tsv':a.fields.resolve(),'workload':Path(__file__).with_name('workload.sh')}
    # This is admission only. Neither diagnostic callers nor a refused
    # component are executed or credited as in-place replacements.
    guest(work,out,a.image.resolve(),files,'/bin/busybox taskset -c 0 /loader /component.o /output/component /fields.tsv > /output/loader.log 2>&1\necho $? > /output/loader.rc\n','preflight')
    print('Complete component KVM admission retained',flush=True)

if __name__=='__main__':main()
