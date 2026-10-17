#!/usr/bin/env python3
"""Price the exact record-word check on a real current-task mask load."""
import argparse,gzip,hashlib,importlib.util,json,shlex,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=ROOT/'results/wk-sched-compiler-refresh-20261016T062409Z/sched'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
from hub_sources import snapshot
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','kvm'],required=True);a=p.parse_args()
raw=a.out.resolve();work=raw/'work';work.mkdir(parents=True,exist_ok=True)
frozen_identity=json.load(gzip.open(BASE/'identity.json.gz','rt'));image=Path(frozen_identity['kernel_build']);wk.KERNEL_BUILD=image;wk.BPF_CPU='v4'
env=wk.environment()
def pack(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data if isinstance(data,bytes) else json.dumps(data,sort_keys=True).encode(),mtime=0))
def command(label,args):
 args=list(map(str,args));r=subprocess.run(args,env=env,capture_output=True)
 pack(raw/(label+'.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode();return r.stdout
if a.stage=='build':
 frozen=snapshot(ROOT,frozen_identity['git'],store=work/'sources').root
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 includes=['-I'+str(frozen),'-I'+str(sdk/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','transformutils','irreader','bitwriter','linker','object'],text=True))
 command('check-build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',*includes,HERE / '../archive/typed-memory/sched-record-word-checks/check.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'checks.so'])
 command('fixture-build',['clang++-18','-O2',*flags,'-std=c++17',*includes,HERE/'fixture.cpp','-o',work/'fixture'])
 command('join-build',['clang++-18','-O2',*flags,'-std=c++17',HERE / '../archive/typed-memory/sched-explicit-checks/cost-shape.cpp','-o',work/'join'])
 with zipfile.ZipFile(BASE/'module-sources.zip') as z:source=gzip.decompress(z.read('units/4014.bc.gz'))
 (work/'source.bc').write_bytes(source);pack(raw/'source.bc.gz',source)
 for name in ['workers','roots']:command(name,['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-ffreestanding','-emit-llvm','-c',HERE/(name+'.c'),'-o',work/(name+'.bc')])
 command('fixture',[work/'fixture',work/'workers.bc',work/'source.bc',work/'roots.bc',work/'before.bc'])
 command('check',['opt-18','-load-pass-plugin='+str(work/'checks.so'),'-passes=proto-record-word-checks,verify',work/'before.bc','-o',work/'all-checked.bc'])
 command('join',[work/'join',work/'before.bc',work/'all-checked.bc',work/'joined.bc'])
 command('dce',['opt-18','-passes=globaldce,verify',work/'joined.bc','-o',work/'cost.bc'])
 command('emit',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',work/'cost.bc','-o',work/'cost.o'])
 command('disassembly',['llvm-objdump-18','-dr',work/'cost.o'])
 for name in ['before.bc','cost.bc','cost.o']:pack(raw/(name+'.gz'),(work/name).read_bytes())
 command('control-build',['clang++-18','-O2','-static',*includes,HERE/'control.cpp',sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',work/'control'])
 pack(raw/'identity.json.gz',dict(frozen=frozen_identity,source_unit=4014,source_sha256=hashlib.sha256(source).hexdigest(),prototype_sources={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in HERE.iterdir() if f.suffix in ['.cpp','.c','.py']}))
 print('build complete',flush=True)
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 transport.guest(work/'guest',raw/'kvm',image/'arch/x86/boot/bzImage',{'control':work/'control','cost.o':work/'cost.o'},'echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control > /output/control.log 2>&1\necho $? > /output/control.rc\n','cost')
 assert gzip.decompress((raw/'kvm/cost/control.rc.gz').read_bytes()).strip()==b'0','retain the actual failure'
 print('KVM cost complete',flush=True)
