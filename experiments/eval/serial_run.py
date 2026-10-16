#!/usr/bin/env python3
"""Exercise already linked UART functions through normal ttyS1 I/O."""
import argparse
import gzip
import json
from pathlib import Path
import socket
import sys
import threading
import time
from cohort_run import prepare,guest,packed,ROOT

FUNCTIONS=['io_serial_in','io_serial_out','tty_port_default_wakeup','uart_flush_chars']


class Echo:
    def __init__(self,path):
        self.path=path;self.stop=threading.Event();self.received=0;self.sent=0;self.errors=[]
        self.thread=threading.Thread(target=self.run,daemon=True)
    def run(self):
        peer=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);peer.settimeout(.1)
        try:
            while not self.stop.is_set():
                try:peer.connect(str(self.path));break
                except (FileNotFoundError,ConnectionRefusedError):time.sleep(.01)
            else:return
            while not self.stop.is_set():
                try:data=peer.recv(65536)
                except socket.timeout:continue
                if not data:break
                self.received+=len(data);peer.sendall(data);self.sent+=len(data)
        except OSError as error:
            if not self.stop.is_set():self.errors.append(str(error))
        finally:peer.close()
    def __enter__(self):self.thread.start();return self
    def __exit__(self,*unused):self.stop.set();self.thread.join(2)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['handoff','image','sdk','libbpf','scheduler-load','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve()
    inputs,rows=prepare(a,FUNCTIONS,ROOT/'experiments/eval/overhead/serial_workload.c')
    packed(out/'serial-run-source.py.gz',Path(__file__).read_bytes())
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,functions=FUNCTIONS,versions='two independent copies of unchanged Linux bodies',peer='host Python Unix socket byte echo',device='/dev/ttyS1',baud=115200,packets_per_case=64,packet_sizes=[16,256],serial_not_console=True,post_rollback_extra=True),indent=2).encode())
    files={path.name:path for path in inputs.iterdir()if path.is_file()and path.name not in ['field_authority.o','field_authority_load.o']}
    plans=[(Path('ordinary/repeat-00'),['native-plain','compiled-plain']),
           (Path('ordinary/repeat-01'),['compiled-plain','native-plain']),
           (Path('coverage'),['native-counted','compiled-counted']),
           (Path('observed'),['native-observed','compiled-observed'])]
    for group,arms in plans:
        for arm in arms:
            mode,observation=arm.split('-')
            # QEMU's explicit first serial port keeps console output separate.
            sock=work/('uart-'+str(len(list(work.glob('uart-*.done'))))+'.sock')
            extra=['-monitor','none','-serial','stdio','-serial','unix:'+str(sock)+',server=on,wait=off']
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_JOB_COUNTS=1 EV_RECOVERY_EXTRA=1 EV_OBSERVE_FUNCTION='+','.join(FUNCTIONS)+' /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'),launch.encode())
            with Echo(sock)as echo:
                try:guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm,extra_qemu_args=extra)
                finally:packed(out/group/(arm+'-peer.json.gz'),json.dumps(dict(received=echo.received,sent=echo.sent,errors=echo.errors)).encode())
            sock.unlink(missing_ok=True);sock.with_suffix('.done').touch()
            base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
            if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
            summary=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,peer_bytes=echo.sent,**summary)),flush=True)
            if summary['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()
