#!/usr/bin/env python3
"""Focused opcode-family KVM control. WK owns full-image admission."""
import gzip,hashlib,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-locked-byte'
RAW=ROOT/'results/u-locked-bits-20261011'
IMAGE=ROOT/'.build/u-percpu-symbols/kernel'
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def pack(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 global RAW
 if len(sys.argv)>1:
  if sys.argv[1]=='--selected':
   selected();return
  if sys.argv[1] not in ('--stack-policy','--scratch-before','--r3-state'):raise ValueError(sys.argv[1])
  RAW=RAW/sys.argv[1][2:]
 RAW.mkdir()
 spec=importlib.util.spec_from_file_location('u_locked_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.BUILD=BUILD;helper.RAW=RAW
 sources=['kernel/kernel/ebpfos/locked_bits.c','kernel/kernel/ebpfos/koperation_locked_bits.generated.h',
 'kernel/kernel/ebpfos/koperation_local_bits.h','kernel/kernel/ebpfos/koperation_local_bits.generated.h',
 'tools/componentizer/idioms/percpu_local_bits.h','tools/componentizer/idioms/percpu_local_bits_data.h',
 'tools/componentizer/idioms/locked_bits_footprint.h','tools/componentizer/idioms/field_write_table.cpp',
 'tools/componentizer/idioms/koperation_bindings.cpp','tools/componentizer/idioms/test_locked_bits.py',
 'tests/typed-kernel-memory/locked_bits.cpp','tests/typed-kernel-memory/percpu_store_source.c',
 'tests/typed-kernel-memory/percpu_store_execute.cpp','tests/typed-kernel-memory/percpu_store_driver.cpp']
 for p in sources+[str(Path(__file__).relative_to(ROOT))]:pack(RAW/'sources'/(Path(p).name+'.gz'),(ROOT/p).read_bytes())
 for p in BUILD.glob('*.log'):pack(RAW/'diagnostics'/(p.name+'.gz'),p.read_bytes())
 for folder in ['host','host-metadata','selected','compile-logs-source',
                *[p.name for p in BUILD.glob('compile-logs-*-*')], 'compile-logs-r3']:
  for p in (BUILD/folder).glob('*'):
   if p.is_file():pack(RAW/folder/(p.name+'.gz'),p.read_bytes())
 for p in ['store-source.bc','store-context.bc','store.o','store.fields','store.sites',
           'selected-compile.json','build-commands.json','r3-build-commands.json','matrix','bpf','native',
           'tools/bindings.so','tools/assembly.so','tools/field-tool']:
  pack(RAW/'artifacts'/(p.replace('/','_')+'.gz'),(BUILD/p).read_bytes())
 identities={}
 for label,p in [('candidate_image',IMAGE/'arch/x86/boot/bzImage'),('candidate_btf',IMAGE/'vmlinux'),
                 ('config',IMAGE/'.config'),('canonical_image',CANONICAL/'image.bzImage'),
                 ('canonical_ir',CANONICAL/'linked-ir.bc'),('libbpf',BUILD/'libbpf/libbpf.a')]:
  identities[label]=dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
 pack(RAW/'identity.json.gz',json.dumps(identities,indent=2).encode())
 candidate=helper.guest('candidate',IMAGE/'arch/x86/boot/bzImage',
  '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n/matrix > matrix.txt 2>&1\necho MATRIX_RC=$?\n/bpf /store.o /store.fields > execution.csv 2> execution.stderr\necho EXECUTION_RC=$?',
  [(BUILD/p,p) for p in ['matrix','bpf','store.o','store.fields']])
 if len(sys.argv)>1 and sys.argv[1]=='--scratch-before':
  for name,data in candidate.items():pack(RAW/'candidate'/(name+'.gz'),data)
  print(candidate.get('matrix.txt',b'').decode(),flush=True);return
 native=helper.guest('native',CANONICAL/'image.bzImage','/native > /output/execution.csv 2> /output/execution.stderr\necho EXECUTION_RC=$?',[(BUILD/'native','native')])
 for label,records in [('candidate',candidate),('native',native)]:
  for name,data in records.items():pack(RAW/label/(name+'.gz'),data)
 print(candidate.get('matrix.txt',b'').decode(),flush=True)
 print(candidate.get('execution.stderr',b'').decode()[-2500:],flush=True)
 print('candidate_records',len(candidate.get('execution.csv',b'').splitlines()),
       'native_records',len(native.get('execution.csv',b'').splitlines()),
       'equal',candidate.get('execution.csv')==native.get('execution.csv'),flush=True)
def selected():
 raw=RAW/'selected-load';raw.mkdir()
 spec=importlib.util.spec_from_file_location('u_selected_locked',ROOT/'experiments/u-imports/atomic-retry-20261011.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.BUILD=BUILD;helper.RAW=raw
 indices=['10780','11440','12640']
 for index in indices:
  for suffix in ['.o','.fields','.sites','-load.bc']:
   pack(raw/'artifacts'/(index+suffix+'.gz'),(BUILD/(index+suffix)).read_bytes())
 for path in ['loader','selected-build-commands.json']:pack(raw/'artifacts'/(path+'.gz'),(BUILD/path).read_bytes())
 files=[(BUILD/'loader','loader')]+[(BUILD/(i+s),i+s) for i in indices for s in ['.o','.fields']]
 commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'+ '\n'.join('/loader /'+i+'.o /output/'+i+' /'+i+'.fields > /output/'+i+'.libbpf 2>&1' for i in indices)
 outputs=helper.guest('selected',IMAGE/'arch/x86/boot/bzImage',commands,files)
 for name,data in outputs.items():pack(raw/'outputs'/(name+'.gz'),data)
 for i in indices:print(i,outputs.get(i+'.json',b'').decode(),flush=True)
if __name__=='__main__':main()
