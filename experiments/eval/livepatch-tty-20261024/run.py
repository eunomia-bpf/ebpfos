#!/usr/bin/env python3
"""Measure global Linux livepatch of the real stable TTY CIBAUD fix."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--image-build',type=Path,default=Path('/var/tmp/wk-livepatch-tty-20261024-01'))
    p.add_argument('--build-image',action='store_true',help='build the comparison image and its modules first')
    p.add_argument('--modules',type=Path,help='reuse an already built pair of livepatch modules')
    p.add_argument('--repeats',type=int,default=128);p.add_argument('--cycles',type=int,default=8)
    a=p.parse_args();w=a.work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True)
    fd=os.open(r/'launch.claim',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd);started=time.monotonic_ns();rc=1
    def run(label,argv):
        argv=list(map(str,argv));q=subprocess.run(argv,cwd=ROOT,capture_output=True)
        packed(r/(label+'-command.json.gz'),dict(argv=argv,returncode=q.returncode));(r/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode()
    try:
        w.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent;build=a.image_build.resolve()
        if a.build_image:
            run('image-build',[sys.executable,here/'build.py','--work',build,'--out',r/'image-build'])
        modules=a.modules.resolve()if a.modules else build/'modules'
        if a.modules is None:
            run('modules',[sys.executable,here/'modules.py','--work',modules,'--image',build/'image','--out',r/'modules'])
        for name in ['probe','control']:
            run(name+'-build',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',here/(name+'.cpp'),'-o',w/name])
            (r/(name+'.cpp.gz')).write_bytes(gzip.compress((here/(name+'.cpp')).read_bytes()))
        (r/'included-probe.cpp.gz').write_bytes(gzip.compress((here.parent/'stable-tty-process-20261024/probe.cpp').read_bytes()))
        files={'probe':w/'probe','control':w/'control','before.ko':modules/'wk_tty_before.ko','fixed.ko':modules/'wk_tty_fixed.ko'}
        steps=['/bin/busybox mkdir -p /tmp']
        def phase(label,repeats=None):
            count=a.repeats if repeats is None else repeats
            return ['/bin/busybox rm -f /output/start',
                f'/control job /output/{label}-old-job.csv /probe old {count} > /output/{label}-old.csv & worker=$!',
                f'/control job /output/{label}-fixed-job.csv /probe fixed {count} > /output/{label}-fixed.csv',
                'result=$?', 'wait "$worker" || exit 1', '[ "$result" -eq 0 ] || exit 1']
        steps+=phase('native')
        steps+=['/control install /before.ko wk_tty_before > /output/install-before.csv || exit 1']
        steps+=phase('before')
        steps+=['/control install /fixed.ko wk_tty_fixed > /output/install-fixed.csv || exit 1']
        steps+=phase('fixed')
        steps+=['/control disable unused wk_tty_fixed > /output/disable-fixed.csv || exit 1']
        steps+=phase('restored')
        steps+=['/control unload unused wk_tty_fixed > /output/unload-fixed.csv || exit 1']
        for cycle in range(a.cycles):
            order=['native','livepatch']if cycle%2==0 else['livepatch','native']
            for arm in order:
                label=f'c{cycle:02d}-{arm}'
                if arm=='livepatch':steps+=[f'/control install /fixed.ko wk_tty_fixed > /output/{label}-install.csv || exit 1']
                steps+=phase(label+'-warm',4)+phase(label)
                if arm=='livepatch':steps+=[f'/control disable unused wk_tty_fixed > /output/{label}-disable.csv || exit 1',f'/control unload unused wk_tty_fixed > /output/{label}-unload.csv || exit 1']
        steps+=['echo 0 > /output/launch.rc']
        launch='\n'.join(steps)+'\n';(r/'launch.sh.gz').write_bytes(gzip.compress(launch.encode()))
        packed(r/'protocol.json.gz',dict(upstream='fada18c48d774b9e837928ecdce6a5d5fdd11ee7',historical_replay=True,repeats=a.repeats,cycles=a.cycles,
            phases=['native','before','fixed','restored'],function='tty_termios_encode_baud_rate',
            groups='two distinct process groups per phase on one kernel; user atomic serializes shared TTY requests',
            timing='two-ioctl pair wall/getrusage CPU; microsecond CPU resolution; no individual function price',
            switch='finit_module/write syscall time and observed livepatch transition completion; no force',
            steady='alternate native/livepatch order across paired cycles; each livepatch arm loads a fresh identical module copy; four-repeat warmup per cell',
            workload='wait4 CPU and wall include fork/exec, user lock, two ioctls and checks; exclude separately recorded patch load/disable/unload',
            process_scope='global livepatch baseline only; per-process framework TTY link still refused',
            image=str(build/'image/arch/x86/boot/bzImage')))
        sys.path.insert(0,str(ROOT));from runtime.link.pipeline import guest
        guest(w,r,build/'image/arch/x86/boot/bzImage',files,launch,'livepatch',memory_mib=4096,timeout_seconds=240,retire_staging=True)
        rc=int(gzip.decompress((r/'livepatch/launch.rc.gz').read_bytes()).strip())
    finally:
        packed(r/'runner-exit.json.gz',dict(returncode=rc,elapsed_ns=time.monotonic_ns()-started))
        (r/'run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    return rc
if __name__=='__main__':raise SystemExit(main())
