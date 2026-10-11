#!/usr/bin/env python3
"""Numeric call observations survive extraction without pointer authority."""
import argparse,csv,json,os,re,subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
typedef unsigned char byte;
word saved;
byte table[32];
extern word unknown(word);
__attribute__((noinline)) word leaf(word n) { return (n&255)^17; }
__attribute__((noinline)) word forward(word n) { return leaf(n)+2; }
__attribute__((noinline)) word result_bits(word n) { return n; }
word length_read(const byte *p,const byte *end) { return forward((word)end-(word)p)+*p; }
word indexed_read(const byte *p,const byte *end,word *out) {
 *out=table[((word)end-(word)p)&31]; return *out+*p;
}
word rebuild(word n) { return *(const byte *)n; }
word rebuild_result(word n) { return *(const byte *)result_bits(n); }
word escape(word n) { saved=n;return n; }
word opaque(word n) { return unknown(n); }
word indexed(word n) { return table[n&31]; }
word indexed_argument(word n,const byte *p) { return p[n&7]; }
word indexed_rebuilt_base(word n) { return ((const byte *)n)[n&7]; }
word indexed_null_base(word n) { return ((const byte *)0)[n&31]; }
'''

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ('units','plugin','baseline-plugin','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
  commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 run('prepare',[a.units.resolve(),'--input',a.out/'source.bc','--prepare','--out',a.out/'prepared'])
 text=run('prepared-ir',['llvm-dis-18',a.out/'prepared/linked.bc','-o','-'])
 positive=('leaf','forward','result_bits','indexed','indexed_argument');excluded=('rebuild','rebuild_result','escape','opaque','indexed_rebuilt_base','indexed_null_base')
 for name in (*positive,*excluded):
  header=next(l for l in text.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
  assert ('"ebpfos.numeric.graph"="numeric"' in header)==(name in positive),header
 run('instructions',['llvm-diff-18',a.out/'source.bc',a.out/'prepared/linked.bc'])
 run('extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--out',a.out/'units'])
 rows=list(csv.DictReader((a.out/'units/functions-0.tsv').open(),delimiter='\t'))
 root=next(x for x in rows if x['function']=='indexed_read');unit=a.out/'units'/(root['id']+'.bc')
 # The unrelated image exercises source debug descriptions without an image prototype.
 (a.out/'image.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 run('image',['clang-18','-target','bpf','-g','-c',a.out/'image.c','-o',a.out/'image.o'])
 old_env=os.environ.get('EBPFOS_TYPE_BTF');os.environ['EBPFOS_TYPE_BTF']=str((a.out/'image.o').resolve())
 try:
  for label,plugin in [('baseline',a.baseline_plugin),('repaired',a.plugin)]:
   run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-types,verify',unit,'-o',a.out/(label+'.bc')])
   result=run(label+'-ir',['llvm-dis-18',a.out/(label+'.bc'),'-o','-'])
   body=re.search(r'^define[^\n]*@indexed_read\(.*?^}',result,re.M|re.S).group()
   assert ('call i64 @__ebpfos_read_8_a1' in body)==(label=='repaired'),label
  run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'repaired.bc','-o',a.out/'twice.bc'])
  # Retain the earlier closed numeric-call reader alongside the new direct
  # index case. Both current compilers must still lower its scalar source read.
  old_root=next(x for x in rows if x['function']=='length_read')
  old_unit=a.out/'units'/(old_root['id']+'.bc')
  for label,plugin in [('baseline',a.baseline_plugin),('repaired',a.plugin)]:
   target=a.out/(label+'-forwarded.bc')
   run(label+'-forwarded',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-types,verify',old_unit,'-o',target])
   result=run(label+'-forwarded-ir',['llvm-dis-18',target,'-o','-'])
   body=re.search(r'^define[^\n]*@length_read\(.*?^}',result,re.M|re.S).group()
   assert 'call i64 @__ebpfos_read_8_a1' in body,label
 finally:
  if old_env is None:os.environ.pop('EBPFOS_TYPE_BTF',None)
  else:os.environ['EBPFOS_TYPE_BTF']=old_env
 # Available changed bodies invalidate both the numeric profile and the caller's read graph.
 changed=text.replace('ret i64 %3,','%address = inttoptr i64 %0 to ptr\n  %new_read = load i8, ptr %address\n  ret i64 %3,',1)
 assert changed!=text
 (a.out/'changed.ll').write_text(changed)
 run('changed-prepare',[a.units.resolve(),'--input',a.out/'changed.ll','--prepare','--out',a.out/'changed-prepared'])
 changed=run('changed-ir',['llvm-dis-18',a.out/'changed-prepared/linked.bc','-o','-'])
 for name in ('leaf','forward'):
  header=next(l for l in changed.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
  assert '"ebpfos.numeric.graph"="numeric"' not in header,header
 assert '"ebpfos.read.graph"="read"' not in next(l for l in changed.splitlines() if l.startswith('define ') and '@length_read(' in l)
 summary=dict(positive_profiles=list(positive),excluded_profiles=list(excluded),extracted_numeric_declaration_retained=True,scalar_call_results_rechecked=True,changed_bodies_rechecked=True,instructions_preserved=True,stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))

if __name__=='__main__':main()
