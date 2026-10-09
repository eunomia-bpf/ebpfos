#!/usr/bin/env python3
"""Decoded read paths do not require closing unrelated scalar consumers."""
import argparse,json,re,subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
struct input { volatile word bits; word other; };
struct input storage;
extern const word *lookup(word);
extern word unknown(const word *);
extern word unknown_word(void);
word decoded(const struct input *p) {
 word bits=p->bits;if(bits&1)return *(const volatile word *)(bits&~7UL);
 return (word)lookup(bits>>3);
}
word global_decoded(void) {word bits=storage.bits;if(bits&1)return *(const word *)(bits&~7UL);return (word)lookup(bits>>3);}
word joined(const struct input *p,const struct input *q,word n) {
 word a=p->bits,b=q->bits,bits=n?a:b;if(bits&1)return *(const word *)(bits&~7UL);
 return (word)lookup((a^b)>>3);
}
word writer(const struct input *p) {word bits=p->bits;if(bits&1){word *q=(word *)(bits&~7UL);*q=17;return *q;}return (word)lookup(bits>>3);}
word escape(const struct input *p) {word bits=p->bits;if(bits&1)return unknown((const word *)(bits&~7UL));return (word)lookup(bits>>3);}
word atomic(const struct input *p) {word bits=__atomic_load_n(&p->bits,__ATOMIC_ACQUIRE);if(bits&1)return *(const word *)(bits&~7UL);return (word)lookup(bits>>3);}
word narrow(const struct input *p) {word bits=*(const volatile unsigned int *)&p->bits;if(bits&1)return *(const word *)(bits&~7UL);return (word)lookup(bits>>3);}
word partial(const struct input *p) {word bits=*(const word *)((const char *)p+1);if(bits&1)return *(const word *)(bits&~7UL);return (word)lookup(bits>>3);}
word declared(const struct input *p __attribute__((btf_decl_tag("arg:ctx")))) {word bits=p->bits;if(bits&1)return *(const word *)(bits&~7UL);return (word)lookup(bits>>3);}
struct owned {word bits __attribute__((btf_decl_tag("ref:owned")));};
word owned(const struct owned *p) {word bits=p->bits;if(bits&1)return *(const word *)(bits&~7UL);return (word)lookup(bits>>3);}
union variant {word bits;const word *pointer;};
word ambiguous(const union variant *p) {word bits=p->bits;if(bits&1)return *(const word *)(bits&~7UL);return (word)lookup(bits>>3);}
word fabricated(const struct input *p,word n) {word bits=n?p->bits:unknown_word();if(bits&1)return *(const word *)(bits&~7UL);return (word)lookup(bits>>3);}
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
 original=run('source-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
 positive=('decoded','global_decoded','joined')
 excluded=('writer','escape','atomic','narrow','partial','declared','owned','ambiguous','fabricated')
 baseline_counts={}
 for label,plugin in [('baseline',a.baseline_plugin),('repaired',a.plugin)]:
  output=a.out/(label+'.bc')
  run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/'source.bc','-o',output])
  ir=run(label+'-ir',['llvm-dis-18',output,'-o','-'])
  for name in (*positive,*excluded):
   target=body(ir,name);count=target.count('call i64 @__ebpfos_read_')
   if label=='baseline':baseline_counts[name]=count
   else:assert count==baseline_counts[name]+(name in positive),(label,name,count)
   # Decoding and other integer observations still consume the same bits.
   normalize=lambda s:re.sub(r'#[0-9]+','#attrs',re.sub(r'%[0-9]+','%ssa',s.split(', !')[0]))
   normalized='\n'.join(normalize(line) for line in target.splitlines())
   source_loads=[line for line in body(original,name).splitlines() if re.search(r'load (volatile |atomic )?i64,',line)]
   # The final load is the decoded read; the first one (two for the join)
   # is source storage. SSA numbering can change after an outlined load.
   for line in source_loads[:2 if name=='joined' else 1]:
    assert normalize(line) in normalized,(label,name,line)
   for line in body(original,name).splitlines():
    if '@lookup(' in line:assert normalize(line) in normalized,(label,name,line)
  if label=='repaired':
   run('repeat',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',output,'-o',a.out/'twice.bc'])
   twice=run('repeat-ir',['llvm-dis-18',a.out/'twice.bc','-o','-'])
   for name in (*positive,*excluded):assert body(ir,name)==body(twice,name),name
 summary=dict(decoded_read_paths=list(positive),excluded=list(excluded),source_word_loads_and_scalar_calls_preserved=True,idempotent=True,admission_claim=False,execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))

if __name__=='__main__':main()
