#!/usr/bin/env python3
"""Measure individual UART packets under native, retarget and no-op controls."""
import argparse
import gzip
import json
from pathlib import Path
import sys
from serial_run import Echo,FUNCTIONS
from cohort_run import prepare,guest,packed,ROOT


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['handoff','image','sdk','libbpf','scheduler-load','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve()
    inputs,rows=prepare(a,FUNCTIONS,ROOT/'experiments/eval/overhead/serial_workload.c')
    for name in ['packet_run.py','serial_run.py']:
        packed(out/(name+'.gz'),Path(__file__).with_name(name).read_bytes())
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,functions=FUNCTIONS,body_change=False,per_packet_timestamps=True,
        controls=['native','retarget','unchanged'],repeat=2,reverse_second_order=True,fixed_rounds=1,
        peer='host Python Unix socket byte echo',device='/dev/ttyS1',baud=115200,packet_sizes=[16,256],packets_per_case=64,
        tracing=False,post_rollback_extra=True),indent=2).encode())
    files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']}
    for repeat in range(2):
        group=Path('repeat-%02d'%repeat)
        arms=['native','retarget','unchanged']
        for arm in arms if repeat==0 else reversed(arms):
            mode='native'if arm=='native'else'compiled'
            sock=work/('uart-'+str(len(list(work.glob('uart-*.done'))))+'.sock')
            extra=['-monitor','none','-serial','stdio','-serial','unix:'+str(sock)+',server=on,wait=off']
            environment='RT_CPU_HOTPLUG=1 EV_RECOVERY_EXTRA=1 EV_SERIAL_PACKETS=1 EV_ONE_WORKLOAD_ROUND=1 '+('EV_LOADED_KEEP_SECOND=1 'if arm=='unchanged'else'')
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+environment+'/bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' plain > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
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
