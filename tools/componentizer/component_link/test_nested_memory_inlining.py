#!/usr/bin/env python3
"""Reach stable memory-call inlining without erasing nested contracts."""
from pathlib import Path
import argparse,subprocess,gzip,json,re,os

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();b=a.out.resolve();b.mkdir(parents=True,exist_ok=True);commands=[];env={k:v for k,v in os.environ.items()if not k.startswith(('EBPFOS_','P_X86_'))}
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True,env=env);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(b/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(b/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout.decode()
 source='''struct cell { unsigned long value; }; struct holder { struct cell *link; };
#define N __attribute__((noinline))
#define T __attribute__((btf_decl_tag("arg:trusted")))
#define NN __attribute__((btf_decl_tag("arg:nonnull")))
N unsigned long writer(struct cell *p) { p->value+=3;return p->value; }
N unsigned long relay1(struct cell *p) { return writer(p); }
N unsigned long relay2(struct cell *p) { return relay1(p); }
N unsigned long required(struct cell *p NN) { p->value+=7;return p->value; }
N unsigned long checked1(struct cell *p) { return required(p); }
N unsigned long checked2(struct cell *p) { return checked1(p); }
N unsigned long protected(struct cell *p T) { return p->value; }
N unsigned long protected_relay(struct cell *p) { return protected(p); }
N unsigned long zero(struct cell *p) { return ++p->value; }
N unsigned long zero_relay(struct cell *p) { return zero(p); }
__attribute__((weak,noinline)) unsigned long weak_relay(struct cell *p) { return writer(p); }
N unsigned long cycle2(struct cell *,unsigned);
N unsigned long cycle1(struct cell *p,unsigned n) { return n?cycle2(p,n-1)+1:p->value; }
N unsigned long cycle2(struct cell *p,unsigned n) { return n?cycle1(p,n-1)+1:p->value; }
N unsigned long cycle_relay(struct cell *p,unsigned n) { return cycle1(p,n); }
unsigned long deep(struct holder *h T) { struct cell *p=h->link;if(!p)return 0;return relay2(p); }
unsigned long guarded(struct holder *h T) { struct cell *p=h->link;if(!p)return 0;return checked2(p); }
unsigned long unchecked(struct holder *h T) { return checked2(h->link); }
unsigned long explicit_contract(struct holder *h T) { return protected_relay(h->link); }
unsigned long invalid_extent(struct holder *h T) { return zero_relay(h->link); }
unsigned long weak(struct holder *h T) { return weak_relay(h->link); }
unsigned long cyclic(struct holder *h T,unsigned n) { return cycle_relay(h->link,n); }
unsigned long undescribed(struct holder *h T) { return relay2(h->link); }
unsigned long (*exported_address)(struct cell *)=relay2;
'''
 (b/'source.c').write_text(source);run('compile',['clang-18','-target','bpf','-O1','-g','-fno-discard-value-names','-fno-optimize-sibling-calls','-S','-emit-llvm',b/'source.c','-o',b/'source.ll']);text=(b/'source.ll').read_text();active='';lines=[]
 for line in text.splitlines():
  if line.startswith('define '):active=re.search(r'@([^ (]+)\(',line)[1]
  if line=='}':active=''
  if active in ['deep','guarded','unchecked','explicit_contract','invalid_extent','weak','cyclic'] and re.search(r'= load ptr,',line):line+=', !ebpfos.btf.pointee !999990'
  if line.startswith('define ')and'@zero('in line:line=line.replace('(ptr','(ptr "ebpfos.required.memory.extent"="0"',1)
  if line.startswith('define ')and'@writer('in line:line=line.replace(' {',' !ebpfos.source.write.fields !999991 !ebpfos.source.write.ranges !999992 !ebpfos.source.write.globals !999993 {')
  lines.append(line)
 text='\n'.join(lines)+'\n!999990=!{i64 19,i64 0}\n!999991=!{!999994}\n!999992=!{!"original range"}\n!999993=!{}\n!999994=!{i64 0,!"cell",!"value",i64 0,i64 8,i64 0,i64 -1}\n';(b/'input.ll').write_text(text)
 def body(s,name):
  m=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',s,re.M|re.S);assert m,name;return m[1]
 rows=[]
 for arm,plugin in [('before',a.before),('after',a.after)]:
  out=b/(arm+'.ll');run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',b/'input.ll','-S','-o',out]);s=out.read_text()
  expected={'deep':None if arm=='after'else'relay1','guarded':None if arm=='after'else'checked1','unchecked':'required'if arm=='after'else'checked1','explicit_contract':'protected','invalid_extent':'zero','weak':'weak_relay','cyclic':'cycle_relay','undescribed':'relay2'}
  for name,callee in expected.items():
   code=body(s,name)
   if callee:assert '@'+callee+'('in code,(arm,name,code)
   else:
    assert not re.search(r'\bcall\b[^\n]*@(?:writer|relay1|relay2|required|checked1|checked2)\(',code),(arm,name,code)
    assert not 'memory.contract.null'in code,(arm,name)
   rows.append(dict(arm=arm,case=name,retained_call=callee or'',new_runtime_check=False))
  if arm=='after':
   assert '!ebpfos.source.write.function'in body(s,'deep')
   for name in ['writer','required']:run('preserve-'+name,['llvm-diff-18',b/'input.ll',out,name])
   run('repeat',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',out,'-o',b/'repeat.bc']);run('repeat-equal',['llvm-diff-18',out,b/'repeat.bc'])
  assert '@exported_address = 'in s and 'ptr @relay2'in s
 (b/'summary.json').write_text(json.dumps(rows,indent=2));print('nested memory controls',len(rows),'source exports preserved; final pass stable')
if __name__=='__main__':main()
