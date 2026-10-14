#!/usr/bin/env python3
"""Check BPF ELF preparation drops native unwind metadata while preserving code."""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path

def executable(path):
 b=path.read_bytes();assert b[:6]==b'\x7fELF\x02\x01'
 table=struct.unpack_from('<Q',b,40)[0];size,count,names=struct.unpack_from('<HHH',b,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',b,table+i*size) for i in range(count)];strings=sections[names];text=b[strings[4]:strings[4]+strings[5]]
 return {text[s[0]:].split(b'\0',1)[0].decode():b[s[4]:s[4]+s[5]] for s in sections if s[2]&4}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',required=True,type=Path);p.add_argument('--previous-prepare',required=True,type=Path);p.add_argument('--linker',required=True,type=Path);a=p.parse_args()
 def run(argv,ok=True):
  r=subprocess.run([str(x) for x in argv],capture_output=True)
  if ok and r.returncode:raise RuntimeError(r.stderr.decode())
  return r
 with tempfile.TemporaryDirectory(prefix='bpf-native-unwind-') as directory:
  w=Path(directory);(w/'provider.c').write_text('unsigned remote(unsigned v){return v+1;}\n');(w/'caller.c').write_text('extern unsigned remote(unsigned);unsigned root(unsigned v){return remote(v);}\n')
  for name in ('provider','caller'):
   run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',w/(name+'.c'),'-o',w/(name+'.bc')])
   text=run(['llvm-dis-18',w/(name+'.bc'),'-o','-']).stdout.decode().replace(' nounwind','').replace(' = { }',' = { noinline }')
   (w/(name+'.ll')).write_text(text);run(['llvm-as-18',w/(name+'.ll'),'-o',w/(name+'.bc')])
   for label,plugin in [('old',a.previous_prepare),('new',a.prepare)]:
    run(['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-component-elf,verify',w/(name+'.bc'),'-o',w/(name+'-'+label+'.bc')])
    run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(name+'-'+label+'.bc'),'-o',w/(name+'-'+label+'.o')])
   assert executable(w/(name+'-old.o'))==executable(w/(name+'-new.o'))
  bad=run([a.linker,w/'old-linked.o',w/'provider-old.o',w/'caller-old.o'],False)
  assert bad.returncode and b'relocation against STT_SECTION in non-exec section' in bad.stderr
  run([a.linker,w/'new-linked.o',w/'provider-new.o',w/'caller-new.o'])
  (w/'exception.ll').write_text('''target triple = "bpf"
declare i32 @personality(...)
declare void @external()
define i32 @may_throw() personality ptr @personality {
entry:
 invoke void @external() to label %ok unwind label %eh
ok:
 ret i32 0
eh:
 %landing = landingpad {ptr,i32} cleanup
 resume {ptr,i32} %landing
}
''')
  bad=run(['opt-18','-load-pass-plugin='+str(a.prepare),'-passes=ebpfos-component-elf,verify',w/'exception.ll','-o',w/'exception.bc'],False)
  assert bad.returncode and b'BPF component cannot preserve exception unwinding' in bad.stderr
  print(json.dumps(dict(executable_sections_unchanged=2,legacy_link_refusal_reproduced=True,ordinary_link_passes=True,actual_exception_path_refused=True,scope='host LLVM/BTF/ELF checks; no KVM claim')))
if __name__=='__main__':main()
