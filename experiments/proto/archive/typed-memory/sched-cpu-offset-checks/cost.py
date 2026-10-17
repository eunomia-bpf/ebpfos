#!/usr/bin/env python3
"""Build and time the checked CPU-selection fragment, not scheduler bodies."""
import argparse,gzip,hashlib,importlib.util,json,os,shlex,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','kvm'],required=True);a=p.parse_args();raw=a.out.resolve();work=raw/'work/cost';work.mkdir(exist_ok=True)
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));image=Path(identity['frozen']['kernel_build']);env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'))
def command(label,args):
 args=list(map(str,args));r=subprocess.run(args,env=env,capture_output=True);dest=raw/'cost'/(label+'.gz');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr,mtime=0));r.check_returncode();return r.stdout
if a.stage=='build':
 sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from hub_sources import snapshot
 frozen=snapshot(ROOT,identity['frozen']['git'],store=raw/'work/sources').root;sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 includes=['-I'+str(frozen),'-I'+str(sdk/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','bitwriter','linker','transformutils','analysis','object'],text=True))
 command('fixture-build',['clang++-18','-O2',*flags,'-std=c++17',*includes,HERE/'fixture.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',work/'fixture'])
 with zipfile.ZipFile(Path(identity['baseline'])/'module-sources.zip') as z:(work/'source.bc').write_bytes(gzip.decompress(z.read('units/3733.bc.gz')))
 for name in ['workers','roots']:command(name,['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-ffreestanding','-emit-llvm','-c',HERE/(name+'.c'),'-o',work/(name+'.bc')])
 command('recipe',[work/'fixture','--recipe',work/'workers.bc',work/'source.bc',image/'vmlinux',work/'recipe.bc'])
 result=command('shape',['opt-18','-load-pass-plugin='+str(raw/'work/cpu-offset.so'),'-passes=proto-cpu-offset-checks,verify',work/'recipe.bc','-o',work/'checked.bc']);assert json.loads(result)['checks']==6
 command('bound',[work/'fixture','--bound',work/'checked.bc',work/'roots.bc','unused',work/'cost.bc'])
 command('emit',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',work/'cost.bc','-o',work/'cost.o'])
 command('control-build',['clang++-18','-O2','-static',*includes,HERE/'control.cpp',sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',work/'control'])
 for name in ['recipe.bc','checked.bc','cost.bc','cost.o']:(raw/'cost'/(name+'.gz')).write_bytes(gzip.compress((work/name).read_bytes(),mtime=0))
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 transport.guest(raw/'work/cost-guest',raw/'cost/kvm',image/'arch/x86/boot/bzImage',{'control':work/'control','cost.o':work/'cost.o'},'echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control > /output/control.log 2>&1\necho $? > /output/control.rc\n','cost')
 assert gzip.decompress((raw/'cost/kvm/cost/control.rc.gz').read_bytes()).strip()==b'0','retain actual cost failure'
print('cost',a.stage,'complete',flush=True)
