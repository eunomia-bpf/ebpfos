"""Measure a real exported kernel function through native/livepatch/ftrace."""
from functools import partial
from tools.common import run_logged
from tools import toolchain
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.kvm_guest import guest


def packed(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(data if isinstance(data,bytes)else json.dumps(data).encode()))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['work','out','report']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--image-build',type=Path,default=ROOT/'.build/wk-link-image/image')
    p.add_argument('--cycles',type=int,default=9)
    a=p.parse_args();w=a.work.resolve();r=a.out.resolve();out=a.report.resolve();image=a.image_build.resolve()
    for d in [w,r,out]:d.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PATH='/workspaces/canonical/20261006-2d3e88d9f/native-encoder:'+os.environ['PATH'])
    def command(label,argv):
        argv=list(map(str,argv));q=subprocess.run(argv,cwd=ROOT,env=env,capture_output=True)
        packed(r/(label+'-command.json.gz'),dict(argv=argv,returncode=q.returncode));packed(r/(label+'.log.gz'),q.stdout+q.stderr);q.check_returncode()
    command = partial(run_logged, rc_key='returncode', label_key=None, record_compressed=True, indent=None)
    original=(image.parent/'source/lib/math/int_sqrt.c').read_bytes()
    (w/'original-source.c').write_bytes(original);packed(r/'original-source.c.gz',original)
    live='''#include <linux/module.h>
#include <linux/livepatch.h>
#define int_sqrt wk_live_int_sqrt
#include "original-source.c"
static struct klp_func funcs[]={{.old_name="int_sqrt",.new_func=wk_live_int_sqrt},{}};
static struct klp_object objects[]={{.funcs=funcs},{}};
static struct klp_patch patch={.mod=THIS_MODULE,.objs=objects,.replace=true};
static int __init start(void){return klp_enable_patch(&patch);}
static void __exit stop(void){}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");MODULE_INFO(livepatch,"Y");
'''
    trampoline=Path(__file__).with_name('tty_trampoline.c').read_text()
    begin=trampoline.index('#define tty_termios_baud_rate')
    end=trampoline.index('static void notrace redirect')
    trampoline=trampoline[:begin]+'#define int_sqrt wk_tramp_int_sqrt\n#include "original-source.c"\n'+trampoline[end:]
    trampoline=trampoline.replace('tty_termios_encode_baud_rate','int_sqrt')
    sources={'call_probe.c':Path(__file__).with_name('call_probe.c').read_bytes(),
             'call_live.c':live.encode(),'call_trampoline.c':trampoline.encode()}
    for name,data in sources.items():(w/name).write_bytes(data);packed(r/(name+'.gz'),data)
    (w/'Makefile').write_text('obj-m += call_probe.o call_live.o call_trampoline.o\n')
    command(['make', '-C', image, 'LLVM=-18', 'LLVM_IAS=1', 'M=' + str(w), '-j2', 'modules'], r / ('modules' + '.log.gz'), record=r / ('modules' + '-command.json.gz'), label='modules', cwd=ROOT, env=env)
    command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'baseline-livepatch-control', '--output', w / 'control'], r / ('control' + '.log.gz'), record=r / ('control' + '-command.json.gz'), label='control', cwd=ROOT, env=env)
    files={'control':w/'control',**{name+'.ko':w/(name+'.ko')for name in ['call_probe','call_live','call_trampoline']}}
    steps=[]
    for cycle in range(a.cycles):
        order=['native','livepatch','trampoline'];order=order[cycle%3:]+order[:cycle%3]
        for arm in order:
            label=f'c{cycle:02d}-{arm}'
            if arm=='livepatch':steps.append(f'/control install /call_live.ko call_live > /output/{label}-install.csv || exit 1')
            elif arm=='trampoline':steps.append(f'/bin/busybox insmod /call_trampoline.ko || exit 1')
            steps += ['/bin/busybox insmod /call_probe.ko || exit 1',
                f'/bin/busybox cat /sys/module/call_probe/parameters/elapsed > /output/{label}-elapsed',
                f'/bin/busybox cat /sys/module/call_probe/parameters/checksums > /output/{label}-checksums',
                '/bin/busybox rmmod call_probe || exit 1']
            if arm=='livepatch':steps += [f'/control disable unused call_live > /output/{label}-disable.csv || exit 1',
                f'/control unload unused call_live > /output/{label}-unload.csv || exit 1']
            elif arm=='trampoline':steps.append('/bin/busybox rmmod call_trampoline || exit 1')
    steps.append('echo 0 > /output/launch.rc');launch='\n'.join(steps)+'\n';packed(r/'launch.sh.gz',launch.encode())
    guest(w,r,image/'arch/x86/boot/bzImage',files,launch,'calls',memory_mib=4096,timeout_seconds=300,retire_staging=True)
    code=int(gzip.decompress((r/'calls/launch.rc.gz').read_bytes()));packed(r/'exit.json.gz',dict(returncode=code))
    if code:raise RuntimeError('call benchmark failed; raw retained')
    report(a)


def report(a):
    r=a.out.resolve();out=a.report.resolve();out.mkdir(parents=True,exist_ok=True)
    rows=[];medians={};checksums=set()
    for path in sorted((r/'calls').glob('*-elapsed.gz')):
        label=path.name.removesuffix('-elapsed.gz');cycle,arm=label.split('-',1)
        times=list(map(int,gzip.decompress(path.read_bytes()).strip().split(b',')))
        values=list(map(int,gzip.decompress((r/'calls'/(label+'-checksums.gz')).read_bytes()).strip().split(b',')))
        if len(times)!=16 or len(values)!=16:raise RuntimeError('missing call samples')
        checksums.update(values)
        # The first two samples warm the same loaded caller/target pair.
        medians[cycle,arm]=statistics.median(times[2:])/131072
        for sample,elapsed in enumerate(times):rows.append(dict(cycle=cycle,arm=arm,sample=sample,
            calls=131072,elapsed_ns=elapsed,ns_per_call=elapsed/131072,checksum=values[sample],source=str(path.relative_to(ROOT))))
    if len(checksums)!=1:raise RuntimeError('native and replaced int_sqrt checksums differ')
    ratios={arm:statistics.median(medians[f'c{c:02d}',arm]/medians[f'c{c:02d}','native']for c in range(a.cycles))for arm in ['livepatch','trampoline']}
    with(out/'results.csv').open('w')as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    with(out/'summary.csv').open('w')as f:
        writer=csv.writer(f,lineterminator='\n');writer.writerow(['arm','median_ns_per_call','median_paired_ratio'])
        for arm in ['native','livepatch','trampoline']:writer.writerow([arm,statistics.median(medians[f'c{c:02d}',arm]for c in range(a.cycles)),ratios.get(arm,1)])
    (out/'config.json').write_text(json.dumps(dict(raw=str(r.relative_to(ROOT)),cycles=a.cycles,calls_per_sample=131072,samples=16,warm_samples_excluded=2,function='int_sqrt'),indent=2)+'\n')
    (out/'analysis.md').write_text(f'One real KVM guest measures the same exported Linux int_sqrt through native entry, upstream livepatch and an ftrace trampoline across {a.cycles} rotating cycles. Each cell loads a fresh identical caller, records 16 batches of 131,072 direct kernel calls and excludes the first two warm samples; every checksum agrees across arms. Median paired elapsed-per-call ratios are {ratios["livepatch"]:.4f} for livepatch and {ratios["trampoline"]:.4f} for the trampoline. Time includes the identical loop, XOR and two clock reads per batch; preemption is disabled during each batch, interrupts remain enabled, and no empty-loop subtraction or isolated instruction cost is claimed. This supplies a native per-call comparison; it establishes no eBPF cost or process-isolation result. Raw `{r.relative_to(ROOT)}/`; [sample CSV](results.csv), [summary CSV](summary.csv).\n')
