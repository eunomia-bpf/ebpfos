#!/usr/bin/env python3
"""Focused GS instruction-family and two canonical bodies; WK owns full runs."""
import csv,gzip,hashlib,importlib.util,io,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-gs-arithmetic'
RAW=ROOT/'results/u-percpu-arithmetic-20261011'
IMAGE=ROOT/'.build/u-percpu-symbols/kernel'
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def pack(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 if len(sys.argv)>1 and sys.argv[1]=='--selected':
  selected(sys.argv[2] if len(sys.argv)>2 else 'selected-current-loader');return
 tag=sys.argv[1] if len(sys.argv)>1 else 'final'
 out=RAW/tag;out.mkdir(parents=True)
 spec=importlib.util.spec_from_file_location('u_arith_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.BUILD=BUILD;helper.RAW=out
 sources=['kernel/kernel/ebpfos/percpu_arithmetic.c','kernel/kernel/ebpfos/Makefile',
 'tests/typed-kernel-memory/percpu_store_storage.c','tests/typed-kernel-memory/percpu_arithmetic.cpp',
 'tests/typed-kernel-memory/percpu_store_source.c','tests/typed-kernel-memory/percpu_store_execute.cpp',
 'tools/componentizer/idioms/percpu_effects.h','tools/componentizer/idioms/percpu_local_effects.h',
 'tools/componentizer/idioms/percpu_store_footprint.h','tools/componentizer/idioms/field_write_table.cpp',
 'tools/componentizer/idioms/koperation_bindings.cpp',
 'tools/componentizer/idioms/test_percpu_arithmetic.py',str(Path(__file__).relative_to(ROOT))]
 for p in sources:pack(out/'sources'/(p.replace('/','_')+'.gz'),(ROOT/p).read_bytes())
 for p in ['build.py','build-all.log','build-all-commands.json','selected.json','kernel-llvm-build.log',
           'source.bc','source-context.bc','source.o','source.fields','source.sites','source.ll',
           'matrix','native','bpf','loader','tools/kop-bindings.so','tools/field-tool']:
  pack(out/'artifacts'/(p.replace('/','_')+'.gz'),(BUILD/p).read_bytes())
 for folder in [*BUILD.glob('compile-logs-*'),BUILD/'diagnostics',BUILD/'host']:
  for p in folder.iterdir():
   if p.is_file():
    dest=out/folder.name/(p.name if p.name.endswith('.gz') else p.name+'.gz')
    if p.name.endswith('.gz'):dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
    else:pack(dest,p.read_bytes())
 identities={}
 for label,p in [('candidate_image',IMAGE/'arch/x86/boot/bzImage'),('candidate_btf',IMAGE/'vmlinux'),
                 ('config',IMAGE/'.config'),('canonical_image',CANONICAL/'image.bzImage'),
                 ('canonical_ir',CANONICAL/'linked-ir.bc'),('libbpf',ROOT/'.build/u-gs-field-updates/libbpf/libbpf.a'),
                 ('pahole',ROOT/'.build/pahole-globals/build/pahole')]:
  identities[label]=dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
 pack(out/'identity.json.gz',json.dumps(identities,indent=2).encode());pack(out/'config.gz',(IMAGE/'.config').read_bytes())
 candidate=helper.guest('candidate-'+tag,IMAGE/'arch/x86/boot/bzImage',
  '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n/matrix > matrix.txt 2>&1\necho $? > matrix.rc\n/bpf /source.o /source.fields > execution.csv 2> execution.stderr\necho $? > execution.rc',
  [(BUILD/p,p) for p in ['matrix','bpf','source.o','source.fields']])
 for name,data in candidate.items():pack(out/'candidate'/(name+'.gz'),data)
 print(candidate.get('matrix.txt',b'').decode(),flush=True);print(candidate.get('execution.stderr',b'').decode()[-3000:],flush=True)
 if candidate.get('matrix.rc',b'').strip()!=b'0' or candidate.get('execution.rc',b'').strip()!=b'0':raise RuntimeError('candidate control failed; raw retained')
 native=helper.guest('native-'+tag,CANONICAL/'image.bzImage','/native > /output/execution.csv 2> /output/execution.stderr\necho $? > /output/execution.rc',[(BUILD/'native','native')])
 for name,data in native.items():pack(out/'native'/(name+'.gz'),data)
 left=list(csv.DictReader(io.StringIO(candidate['execution.csv'].decode())));right=list(csv.DictReader(io.StringIO(native['execution.csv'].decode())))
 differences=sum(x!=y for x,y in zip(left,right))
 assert native['execution.rc'].strip()==b'0' and len(left)==len(right)==1024 and not differences and all(x['errors']=='0' for x in left+right)
 print('DIFFERENTIAL records=1024 differences=0 annotations=0',flush=True)
 # Load only the two selected canonical bodies whose sources contain the rule.
 files=[(BUILD/'loader','loader')];names=[]
 for number in ('4686','4687'):
  if not (BUILD/(number+'.o')).is_file():continue
  names.append(number)
  for suffix in ('.o','.fields','.ll','.sites'):
   p=BUILD/(number+suffix);pack(out/'selected'/(p.name+'.gz'),p.read_bytes())
   if suffix in ('.o','.fields'):files.append((p,p.name))
 if names:
  outputs=helper.guest('selected-'+tag,IMAGE/'arch/x86/boot/bzImage',
   '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+ '\n'.join('/loader /'+i+'.o /output/'+i+' /'+i+'.fields > /output/'+i+'.libbpf 2>&1' for i in names),files)
  for name,data in outputs.items():pack(out/'selected'/(name+'.gz'),data)
  for i in names:
   verdict=json.loads(outputs[i+'.json']);print(i,json.dumps(verdict),flush=True)
   assert verdict['rc']==0,verdict
def selected(tag):
 out=RAW/tag;out.mkdir(parents=True)
 spec=importlib.util.spec_from_file_location('u_arith_selected',ROOT/'experiments/u-imports/atomic-retry-20261011.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.BUILD=BUILD;helper.RAW=out
 files=[(BUILD/'loader','loader')]
 for number in ('4686','4687'):
  for suffix in ('.o','.fields'):
   p=BUILD/(number+suffix);files.append((p,p.name));pack(out/'artifacts'/(p.name+'.gz'),p.read_bytes())
 for path in ('loader','loader-build.log','loader-build-command.json'):
  pack(out/'artifacts'/(path+'.gz'),(BUILD/path).read_bytes())
 for path in ('field_authority.o','field_authority_load.o'):
  p=ROOT/'.build/u-gs-field-updates'/path;pack(out/'artifacts'/(path+'.gz'),p.read_bytes())
 pack(out/'sources/field_authority.c.gz',(ROOT/'tools/componentizer/idioms/field_authority.c').read_bytes())
 outputs=helper.guest(tag,IMAGE/'arch/x86/boot/bzImage',
  '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+ '\n'.join('/loader /'+i+'.o /output/'+i+' /'+i+'.fields > /output/'+i+'.libbpf 2>&1' for i in ('4686','4687')),files)
 for name,data in outputs.items():pack(out/'outputs'/(name+'.gz'),data)
 for i in ('4686','4687'):print(i,outputs[i+'.json'].decode(),flush=True)
if __name__=='__main__':main()
