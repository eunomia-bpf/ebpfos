#!/usr/bin/env python3
"""Focused instruction-family replay; frozen tools are prepared beside this script.
No whole-image run. Matching-image BTF supplies the original CPU-number offset.
"""
import csv,gzip,hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];B=R/'.build/u-cpu-bindings-next';T=B/'tools';K=R/'.build/wk-typed-store-abcf8e9b6/image';RAW=R/'results/u-cpu-bindings-20261011'
def run(label,args,env=None):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);(RAW/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));print(label,p.returncode,p.stderr.decode()[-1000:],flush=True);p.check_returncode();return p.stdout
common=['clang++-18','-O2','-static','-std=c++17','-I',R/'kernel/tools/lib','-I',R/'kernel/tools/include','-I',R/'kernel/tools/include/uapi']
libs=[R/'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
# This is the historical nine-case replay on abcf8e9b6; retain its source
# contract while the current control adds independently checked globals.
source=B/'historical-operands.cpp'
source.write_bytes(run('historical-source',['git','show','d71882508:tests/typed-kernel-memory/percpu_operands.cpp']))
run('control-build',[*common,source,*libs,'-o',B/'operand-bpf'])
raw=run('describe',[B/'operand-bpf','describe',K/'vmlinux']);offset,size=map(int,raw.split());(B/'layout.json').write_text(json.dumps(dict(offset=offset,size=size)))
run('source',['clang-18','-O2','-g','-DCPU_NUMBER_OFFSET='+str(offset),'-emit-llvm','-c',R/'tests/typed-kernel-memory/percpu_operands.c','-o',B/'operands.bc'])
env={**os.environ,'EBPFOS_TYPE_BTF':str(K/'vmlinux')}
run('lower',['opt-18','-load-pass-plugin='+str(T/'kop-bindings.so'),'-load-pass-plugin='+str(T/'assembly.so'),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify',B/'operands.bc','-o',B/'operands-lowered.bc'],env)
run('llc',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'operands-lowered.bc','-o',B/'operands.o'])
run('native-object',['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',B/'operands.bc','-o',B/'operands-native.o'])
run('native-build',[*common,'-DNATIVE_ORACLE',source,B/'operands-native.o',*libs,'-o',B/'operand-native'])
s=importlib.util.spec_from_file_location('g',R/'experiments/u-imports/atomic-retry-20261011.py');h=importlib.util.module_from_spec(s);s.loader.exec_module(h);h.BUILD=B;h.RAW=RAW
h.RAW=RAW/'final';h.RAW.mkdir(exist_ok=True)
commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+f'/control /operands.o {offset} {size} > /output/control.log 2>&1\necho $? > /output/rc'
bpf=h.guest('operand-candidate',K/'arch/x86/boot/bzImage',commands,[(B/'operand-bpf','control'),(B/'operands.o','operands.o')])
print('candidate',bpf['rc'],bpf['control.log'].decode(),flush=True)
native=h.guest('operand-native',R/'/workspaces/canonical/20261006-2d3e88d9f/image.bzImage',f'/control unused {offset} {size} > /output/control.log 2>&1\necho $? > /output/rc',[(B/'operand-native','control')])
print('native',native['rc'],native['control.log'].decode(),flush=True)
for label,out in [('candidate',bpf),('native',native)]:
 for name,data in out.items():(h.RAW/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
assert bpf['rc'].strip()==native['rc'].strip()==b'0'
assert 'effects.csv' in bpf and 'effects.csv' in native
assert len(list(csv.DictReader(bpf['effects.csv'].decode().splitlines())))==1024
assert bpf['effects.csv']==native['effects.csv']
print('matched records=1024; independent qualified globals remain blocked',flush=True)
