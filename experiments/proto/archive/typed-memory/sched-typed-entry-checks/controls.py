#!/usr/bin/env python3
"""Refuse same-layout private-map inputs at the unchanged typed call boundary."""
import argparse,gzip,importlib.util,json,shlex,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();work=raw/'work';arm=raw/'negative';(arm/'load-objects').mkdir(parents=True,exist_ok=True)
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));wk.KERNEL_BUILD=Path(identity['frozen']['kernel_build']);wk.BPF_CPU='v4'
def pack(p,v):p.write_bytes(gzip.compress(v if isinstance(v,bytes) else json.dumps(v).encode(),mtime=0))
def command(label,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);pack(raw/(label+'.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','bitwriter'],text=True))
command('map-control-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'map-control.cpp','-o',work/'map-control'])
for number,name in [('3998','sched_idle_set_state'),('4025','task_woken_rt')]:
 source=work/(number+'-negative-input.bc');target=work/(number+'-negative.bc');obj=work/(number+'-negative.o');source.write_bytes(gzip.decompress((raw/'both/driver-ir'/(number+'.bc.gz')).read_bytes()))
 command('map-control-'+number,[work/'map-control',source,name,target]);pack(arm/(number+'.bc.gz'),target.read_bytes());command('map-control-emit-'+number,['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',target,'-o',obj]);pack(arm/'load-objects'/(number+'.o.gz'),obj.read_bytes());source.unlink();target.unlink();obj.unlink()
(arm/'field-authority.tsv.gz').write_bytes((raw/'both/field-authority.tsv.gz').read_bytes())
if not (arm/'kvm/0.tar.gz').exists():
 done=wk.guest(work,arm,[3998,4025],0,4);assert set(done)=={3998,4025}
print('two same-layout private-object callers checked; retain their exact refusals')
