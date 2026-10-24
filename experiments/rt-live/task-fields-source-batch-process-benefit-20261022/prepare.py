#!/usr/bin/env python3
"""Verify a finite source batch with task and filesystem fields using interfaces from the actual boot image."""
import argparse,gzip,json,lzma,subprocess,tempfile,sys,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--tools',type=Path,default=Path('/var/tmp/rt-group-copy-fault-views-20261022-01/repair'));p.add_argument('--legacy-btf',action='store_true');p.add_argument('--stripped-elf',action='store_true');p.add_argument('--input-tools',type=Path,default=None);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
selected=w/'user-write.def';selected.write_bytes(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
names=w/'names.txt';names.write_text('__x64_sys_sched_get_priority_max\n__x64_sys_sched_get_priority_min\n__x64_sys_umask\n__x64_sys_personality\n');tools=a.tools.resolve()
image=Path('.build/rt-distinct-components-image-20261018-01/policy-selection/workload/live-inputs/bzImage').resolve();phase='pipeline'if a.legacy_btf else'matched-pipeline'if a.stripped_elf else'explicit-btf-pipeline'
# Parse the existing compressed image in RAM; keep shared disk assets in place.
with tempfile.TemporaryDirectory(prefix='rt-batch-process-interface-',dir='/dev/shm')as ram:
 if a.legacy_btf:btf=Path('.build/rt-distinct-components-image-20261018-01/image-imports71/vmlinux').resolve()
 else:
  payload=image.read_bytes();offset=payload.index(b'\xfd7zXZ\0');elf=lzma.LZMADecompressor().decompress(payload[offset:]);btf=Path(ram)/'interface.elf';btf.write_bytes(elf)
  if not a.stripped_elf:
   sys.path.insert(0,str(a.input_tools.resolve()if a.input_tools else w/'input-tools'));from vmlinux_to_elf.core.kallsyms import KallsymsFinder
   decoded=KallsymsFinder(elf,bit_size=64);symbol_names=Path(ram)/'names.txt';symbol_names.write_text(''.join(name[0]+' '+name[1:]+'\n'for name in decoded.symbol_names))
   build=['clang++-18','-O2','-Wall','-Wextra','-Werror',str(Path(__file__).with_name('restore_symbols.cpp')),'-lelf','-o',str(w/'restore-symbols')];subprocess.run(build,check=True)
   # Decode addresses using this kernel's PREL32 layout, not the decoder's old relative-base heuristic.
   symbols_offset=(decoded.kallsyms_token_index_end__offset+3)//4*4
   def allocated_sections(data):
    offset=struct.unpack_from('<Q',data,40)[0];size,count=struct.unpack_from('<HH',data,58);sections=[]
    for index in range(count):
     sh=struct.unpack_from('<IIQQQQIIQQ',data,offset+index*size)
     if sh[2]&2 and sh[1]!=8:sections.append((sh[3],data[sh[4]:sh[4]+sh[5]]))
    return sections
   restore=[str(w/'restore-symbols'),str(btf),str(symbol_names),str(symbols_offset)];q=subprocess.run(restore,capture_output=True,text=True);(r/'restore-symbols-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=restore,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
   assert allocated_sections(elf)==allocated_sections(btf.read_bytes()),'input metadata recovery changed allocated kernel bytes'
  (r/'source-interface.json.gz').write_bytes(gzip.compress(json.dumps(dict(boot_image=str(image),compressed_offset=offset,ELF_bytes=len(elf),storage='temporary_RAM_file;removed_after_prepare;no_shared_disk_image_or_BTF_copy',symbol_decoder='vmlinux-to-elf1.2.1_names_only;Linux7.1_PREL32_addresses',restored_symbols=0 if a.stripped_elf else len(decoded.symbol_names))).encode()))

 for flag,val in [('--functions-file',names),('--work',w/phase),('--out',r/phase),('--runtime-tools',tools/'runtime-tools'),('--compiler-tools',tools/'compiler-tools'),('--jobs','1'),('--native-set',selected),('--native-registry',Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()),('--btf',btf),('--image',image)]:base[base.index(flag)+1]=str(val)
 q=subprocess.run(base,capture_output=True,text=True);(r/(phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=base,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-2200:],q.stderr[-1500:],flush=True);q.check_returncode()
 prepared=json.loads(gzip.decompress((r/phase/'prepared.json.gz').read_bytes()));(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()));print(json.dumps([dict(function=v['function'],status=v['status'],stage=v.get('stage'),reason=(v.get('reason')or'')[:300])for v in prepared]),flush=True)
