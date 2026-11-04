#!/usr/bin/env python3
"""Check that ordinary native and stock-JIT callers retain the no-op call."""
import argparse,csv,gzip,importlib.util,json,re,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed

def audit(raw,label="jit",decode_only=False,function=None):
 w=raw/'work';out=raw/label;context=json.loads(gzip.decompress((raw/'context.json.gz').read_bytes()));image=Path(context['image']);item=next(r for r in csv.DictReader(gzip.open(raw/'manifest.csv.gz','rt'))if r['status']=='ready'and(function is None or r['function']==function))
 if not decode_only:
  out.mkdir()
  packed(out/'audit.py.gz',Path(__file__).read_bytes())
  packed(out/'jit.cpp.gz',(HERE/'jit.cpp').read_bytes())
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'jit.cpp',image.parents[3]/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'jit-control'],'controller')
  path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('wk_void_jit_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  transport.guest(out,w,image,{'control':w/'jit-control','source.o':w/(item['id']+'.o')},f'/control {item["entry"]} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label+'-readback',timeout=120)
 guest=out/(label+'-readback')
 if gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('stock JIT readback failed')
 functions=list(csv.DictReader(gzip.open(guest/'functions.csv.gz','rt')));source=next(r for r in functions if r['function']==item['function']);caller=next(r for r in functions if r['function']==item['entry']);binary=w/'caller.jit';binary.write_bytes(gzip.decompress((guest/(caller['index']+'.jit.gz')).read_bytes()))
 command(out,['objcopy','-I','binary','-O','elf64-x86-64','-B','i386:x86-64','--rename-section','.data=.text,alloc,load,readonly,code,contents',binary,w/'caller-jit.o'],'jit-elf')
 section_json=json.loads(command(out,['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',w/'caller-jit.o'],'jit-section-readback').decode())[0]
 copied=next(bytes(r['Section']['SectionData']['Bytes'])for r in section_json['Sections']if r['Section']['Name']['Name']=='.text')
 if copied!=binary.read_bytes():raise ValueError('ELF conversion lost JIT instruction bytes')
 text=command(out,['llvm-objdump-18','-d','--no-show-raw-insn',w/'caller-jit.o'],'jit-disassembly').decode();calls=[]
 for line in text.splitlines():
  match=re.search(r'^\s*([0-9a-f]+):\s+callq?\s+(0x[0-9a-f]+)',line)
  if match:
   target=(int(match[2],16)+int(caller['address']))&((1<<64)-1)
   if int(source['address'])<=target<int(source['address'])+int(source['jit_bytes']):calls.append(dict(offset=int(match[1],16),target_function=item['function']))
 native=command(out,['llvm-readelf-18','--relocs',w/'native.o'],'native-relocations').decode();bpf=command(out,['llvm-readelf-18','--relocs',w/(item['id']+'-caller.o')],'bpf-relocations').decode();record=dict(source=item['function'],native_call_relocations=sum(item['function']in line for line in native.splitlines()),bpf_call_relocations=sum(item['function']in line for line in bpf.splitlines()),jit_source_calls=calls,diagnostic_KVM_boots=len(list(raw.glob('jit*/*readback/control.rc.gz'))))
 packed(raw/'jit-decoder.py.gz',Path(__file__).read_bytes())
 packed(raw/'call-readback.json.gz',json.dumps(record,indent=2).encode())
 if not calls or not record['native_call_relocations']or not record['bpf_call_relocations']:raise ValueError('no-op source call disappeared')
 with tarfile.open(raw/'work.tar.gz','w:gz')as archive:
  for path in w.iterdir():
   if not path.name.endswith('-guest'):archive.add(path,arcname='work/'+path.name)
 return record
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--label',default='jit');p.add_argument('--decode-only',action='store_true');p.add_argument('--function');a=p.parse_args();print(json.dumps(audit(a.raw.resolve(),a.label,a.decode_only,a.function)),flush=True)
