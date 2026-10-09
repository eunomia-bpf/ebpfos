#!/usr/bin/env python3
"""Indexed global numeric reads retain their source GEPs and access widths."""
import argparse,json,re,subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
volatile word words[16];
volatile unsigned char bytes[16];
struct record { volatile word value; volatile unsigned int other; unsigned int padding; };
struct record records[16];
struct owned { word value __attribute__((btf_decl_tag("ref:owned"))); };
struct owned owned[16];
volatile word tagged[16] __attribute__((btf_decl_tag("owned")));
union variant { word value; const word *pointer; };
union variant variants[16];
const word *pointers[16];
word unbounded(unsigned int n) { return words[n]; }
word byte(unsigned int n) { return bytes[n]; }
word record(unsigned int n) { return records[n].value ^ records[n+1].other; }
word bounded(unsigned int n) { return words[n&15]; }
word guarded(unsigned int n) { if(n>=16)return 0;return words[n]; }
word partial(unsigned int n) { return *(const unsigned int *)&words[n]; }
word atomic(unsigned int n) { return __atomic_load_n(&words[n],__ATOMIC_ACQUIRE); }
word annotated(unsigned int n) { return tagged[n]; }
word owned_cell(unsigned int n) { return owned[n].value; }
word union_cell(unsigned int n) { return variants[n].value; }
const word *pointer_cell(unsigned int n) { return pointers[n]; }
word byte_view(unsigned int n) { return *(const unsigned char *)((const char *)words+n); }
word write(unsigned int n) { words[n]=17;return words[n+1]; }
'''

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ('plugin','baseline-plugin','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
  commands.append(dict(argv=argv,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 def body(s,n):return re.search(r'^define[^\n]*@'+n+r'\(.*?^}',s,re.M|re.S).group()
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 original=run('original-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
 expected={'unbounded':1,'byte':1,'record':2,'write':1}
 excluded=('bounded','guarded','partial','atomic','annotated','owned_cell','union_cell','pointer_cell','byte_view')
 for label,plugin in [('baseline',a.baseline_plugin),('repaired',a.plugin)]:
  output=a.out/(label+'.bc')
  run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/'source.bc','-o',output])
  ir=run(label+'-ir',['llvm-dis-18',output,'-o','-'])
  for name in (*expected,*excluded):
   target=body(ir,name);count=target.count('call i64 @__ebpfos_read_')
   assert count==(expected.get(name,0) if label=='repaired' else 0),(label,name,count)
   normalize=lambda line:re.sub(r'%[0-9]+','%ssa',line.split(', !')[0])
   for line in body(original,name).splitlines():
    if any(op in line for op in ('getelementptr','store volatile','icmp','br i1')):
     assert normalize(line) in '\n'.join(map(normalize,target.splitlines())),(label,name,line)
  if label=='repaired':
   for name in ('__ebpfos_read_64_a8_volatile','__ebpfos_read_32_a8_volatile','__ebpfos_read_8_a1_volatile'):
    assert 'load volatile i'+re.search(r'_read_(\d+)_',name).group(1) in body(ir,name),name
   run('repeat',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',output,'-o',a.out/'twice.bc'])
   twice=run('twice-ir',['llvm-dis-18',a.out/'twice.bc','-o','-'])
   for name in (*expected,*excluded):assert body(ir,name)==body(twice,name),name
 # An absent description or overlapping source record is not a scalar cell.
 wide=body(original,'unbounded').replace('i32','i128').replace('to i64','to i128').replace('i64 %2','i128 %2')
 wide=re.sub(r'zext i128 (%[0-9]+) to i128',r'freeze i128 \1',wide)
 for name,text in [
  ('missing',re.sub(r'(@words =[^\n]*), !dbg ![0-9]+',r'\1',original)),
  ('overlap',re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "other"[^\n]*)offset: 64',r'\1offset: 0',original)),
  ('wide_index',original.replace(body(original,'unbounded'),wide)),
 ]:
  assert text!=original
  path=a.out/(name+'.ll');path.write_text(text)
  run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',path,'-o',a.out/(name+'.bc')])
  ir=run(name+'-ir',['llvm-dis-18',a.out/(name+'.bc'),'-o','-'])
  if name in ('missing','wide_index'):assert 'call i64 @__ebpfos_read_' not in body(ir,'unbounded')
  else:assert 'call i64 @__ebpfos_read_64' not in body(ir,'record')
 summary=dict(selected_reads=expected,excluded=list(excluded)+['missing source','overlapping source','wide index'],source_indices_guards_stores_preserved=True,widths_and_volatility_preserved=True,idempotent=True,admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))

if __name__=='__main__':main()
