#!/usr/bin/env python3
"""Load-only NULL-contract comparison; never execute an invalid control."""
from pathlib import Path
import argparse,gzip,json,os,shlex,subprocess,re,importlib.util,sys
ROOT=Path(__file__).resolve().parents[3];source=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bindings',type=Path);a=p.parse_args();suffix='-bound'if a.bindings else'-final';b=ROOT/('.build/u-memory-contracts-20261017/contracts-kvm'+suffix);r=ROOT/('results/u-memory-contracts-20261017/contracts-kvm'+suffix);b.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);image=Path('/workspaces/canonical/wk-live-20261017/admission/image/vmlinux');env={k:v for k,v in os.environ.items()if not k.startswith(('EBPFOS_','P_X86_'))};env['EBPFOS_TYPE_BTF']=str(image);commands=[]
def run(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True,env=env);commands.append(dict(label=label,argv=args,rc=q.returncode));(r/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(r/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode();return q.stdout.decode()
flags=shlex.split(run('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter']));run('describe-build',['clang++-18',source/'describe.cpp','-I'+str(ROOT/'kernel/tools/lib'),*flags,'-std=c++17','-O1','-l:libbpf.so.1','-lelf','-lz','-o',b/'describe']);size=int(run('opaque-size',[b/'describe','--task-size',image]));files=[];labels=[]
for guarded in [0,1]:
 tag='guarded'if guarded else'unguarded';run(tag+'-source',['clang-18','-O1','-g','-target','bpf','-DTASK_BYTES='+str(size),'-DGUARDED='+str(guarded),'-S','-emit-llvm',source/'contracts.c','-o',b/(tag+'.ll')]);s=(b/(tag+'.ll')).read_text();s,n=re.subn(r'(^define[^\n]*@leaf\(ptr)',r'\1 "ebpfos.required.memory.extent"="4"',s,flags=re.M);assert n==1;(b/(tag+'-input.ll')).write_text(s)
 inp=b/(tag+'-input.ll')
 if a.bindings:
  run(tag+'-bindings',[b/'describe','--bindings-only',inp,a.bindings.resolve(),b/(tag+'-bound.bc')]);inp=b/(tag+'-bound.bc')
 for arm in ['before','guarded-v2']:
  label=arm+'-'+tag;run(label+'-subprograms',['opt-18','-load-pass-plugin='+str(b.parent/(arm+'.so')),'-passes=ebpfos-component-subprograms,verify',inp,'-o',b/(label+'.bc')]);run(label+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',b/(label+'.bc'),'-o',b/(label+'.o')]);labels.append(label+'.o');files.append((b/(label+'.o'),label+'.o'))
run('executor',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi'),source/'contracts.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',b/'contracts']);files.append((b/'contracts','contracts'))
spec=importlib.util.spec_from_file_location('memory_contract_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');guest=importlib.util.module_from_spec(spec);sys.modules[spec.name]=guest;spec.loader.exec_module(guest);guest.BUILD=b/'guests';guest.RAW=r;data=guest.guest('contracts',image.parent/'arch/x86/boot/bzImage','/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/contracts '+' '.join(labels)+' > /output/contracts.csv 2> /output/contracts.stderr\necho $? > /output/rc',files)
for name,body in data.items():(r/(name+'.gz')).write_bytes(gzip.compress(body))
assert data['rc'].strip()==b'0';text=data['contracts.csv'].decode();assert [int(l.split(',')[1])for l in text.splitlines()[1:]]==([1,1,1,1]if a.bindings else[1,0,1,1]);print(text,flush=True)
