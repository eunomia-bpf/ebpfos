#!/usr/bin/env python3
"""Run the paired check-cost diagnostic in real KVM, separate from census."""
import argparse,gzip,importlib.util,json,os,shlex,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
image=Path(json.loads(gzip.decompress((out/'identity.json.gz').read_bytes()))['frozen']['kernel_build'])
env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'))
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode()
inc=['-I'+str(sdk/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','bitwriter','transformutils'],text=True))
command('cost-source',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-ffreestanding','-emit-llvm','-c',*inc,HERE/'cost.bpf.c','-o',w/'cost-before.bc'])
command('cost-checks',['opt-18','-load-pass-plugin='+str(w/'checks.so'),'-passes=proto-array-checks,verify',w/'cost-before.bc','-o',w/'cost-all-checks.bc'])
command('cost-join-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'cost-shape.cpp','-o',w/'cost-join'])
command('cost-join',[w/'cost-join',w/'cost-before.bc',w/'cost-all-checks.bc',w/'cost.bc'])
command('cost-verify',['opt-18','-passes=verify',w/'cost.bc','-disable-output'])
command('cost-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',w/'cost.bc','-o',w/'cost.o'])
command('cost-control-build',['clang++-18','-static','-O2',*inc,HERE/'cost-control.cpp',sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'cost-control'])
spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
transport.guest(w/'cost-guest',out/'cost',image/'arch/x86/boot/bzImage',{'control':w/'cost-control','cost.o':w/'cost.o'},'echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control > /output/control.log 2>&1\necho $? > /output/control.rc\n','cost')
assert gzip.decompress((out/'cost/cost/control.rc.gz').read_bytes()).strip()==b'0','cost refused; retain raw'
print('KVM check-cost diagnostic complete')
