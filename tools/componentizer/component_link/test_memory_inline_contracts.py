#!/usr/bin/env python3
"""Preserve explicit memory contracts with source proofs or retained calls."""
from pathlib import Path
import argparse,gzip,json,re,subprocess

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['before','after','out']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--before-existing-rule',action='store_true',help='baseline already preserves explicit inlining contracts')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode();return q.stdout.decode()
 source='''struct cell { unsigned value; }; struct holder { struct cell *first,*second; };
#define N __attribute__((noinline))
#define T __attribute__((btf_decl_tag("arg:trusted")))
#define Q __attribute__((btf_decl_tag("arg:nullable")))
#define NN __attribute__((btf_decl_tag("arg:nonnull")))
N unsigned writer(struct cell *p NN) { return p ? ++p->value : 0; }
N unsigned two(struct cell *p,struct cell *q NN) { if(q)p->value=q->value;return p->value; }
N unsigned typed(struct cell *p,struct cell *q T) { return p->value=q->value; }
N unsigned inferred(struct cell *p,struct cell *q T) { return p->value=q->value; }
N __attribute__((btf_decl_tag("context_acquire:p"))) unsigned contextual(struct cell *p) { return ++p->value; }
N unsigned ephemeral_helper(struct cell *p T,struct cell *b) { b->value=1;return writer(p); }
unsigned ephemeral(struct holder *h T) { return ephemeral_helper(h->first,h->second); }
extern struct cell *produce(void);
unsigned guarded(struct holder *h T) { struct cell *p=h->first;return p?writer(p):0; }
unsigned unchecked(struct holder *h T) { return writer(h->first); }
unsigned assumed(struct holder *h T) { struct cell *p=h->first;__builtin_assume(p);return writer(p); }
unsigned stale(struct holder *h T) { if(*(struct cell * volatile *)&h->first)return writer(*(struct cell * volatile *)&h->first);return 0; }
unsigned returned(void) { struct cell *p=produce();return p?writer(p):0; }
unsigned selected(struct holder *h T,unsigned which) { struct cell *p=which?h->first:h->second;return p?writer(p):0; }
unsigned each_arm(struct holder *h T,unsigned which) { struct cell *p;if(which){p=h->first;if(!p)return 0;}else{p=h->second;if(!p)return 0;}return writer(p); }
unsigned partial(struct holder *h T,unsigned which) { struct cell *p;if(which){p=h->first;if(!p)return 0;}else{p=h->second;}return writer(p); }
unsigned checked_input(struct cell *p T NN) { return writer(p); }
unsigned nullable_input(struct cell *p T Q) { return writer(p); }
unsigned guarded_input(struct cell *p T Q) { return p?writer(p):0; }
unsigned nonnull_other(struct holder *h T,struct cell *q) { struct cell *p=h->first;if(p && q)return two(p,q);return 0; }
unsigned unchecked_other(struct holder *h T,struct cell *q) { struct cell *p=h->first;if(p)return two(p,q);return 0; }
unsigned typed_other(struct holder *h T,struct cell *q T) { struct cell *p=h->first;if(p)return typed(p,q);return 0; }
unsigned inferred_other(struct holder *h T,struct cell *q T) { struct cell *p=h->first;if(p)return inferred(p,q);return 0; }
unsigned scope_contract(struct cell *p T) { return contextual(p); }
'''
 (a.out/'source.c').write_text(source);run('clang',['clang-18','-O1','-g','-fshort-wchar','-target','bpf','-fno-discard-value-names','-fno-optimize-sibling-calls','-S','-emit-llvm',a.out/'source.c','-o',a.out/'source.ll']);s=(a.out/'source.ll').read_text()
 for n in ['writer','two','typed','inferred','contextual']:
  s,c=re.subn(r'(^define[^\n]*@'+n+r'\(ptr)',r'\1 "ebpfos.required.memory.extent"="4"',s,flags=re.M);assert c==1
 s,n=re.subn(r'(^define[^\n]*@inferred\(ptr[^,]*, ptr)',r'\1 "ebpfos.typed.object"',s,flags=re.M);assert n==1
 s,n=re.subn(r'(^define[^\n]*@ephemeral_helper\(ptr)',r'\1 "ebpfos.typed.object"',s,flags=re.M);assert n==1
 # Descriptions choose inlining; no pointer fact is granted by these fixtures.
 s=re.sub(r'(^\s*%\S+ = (?:load(?: volatile)? ptr|phi ptr|(?:tail )?call ptr)[^\n]*)',r'\1, !ebpfos.btf.pointee !900000',s,flags=re.M);s+='\n!900000=!{i64 1,i64 0}\n';(a.out/'input.ll').write_text(s)
 cases={'guarded':('writer',True,False),'unchecked':('writer',False,False),'assumed':('writer',False,False),'stale':('writer',False,False),'returned':('writer',True,False),'selected':('writer',True,False),'each_arm':('writer',True,False),'partial':('writer',False,False),'checked_input':('writer',True,True),'nullable_input':('writer',False,True),'guarded_input':('writer',True,True),'nonnull_other':('two',False,True),'unchecked_other':('two',False,True),'typed_other':('typed',False,True),'ephemeral':('writer',False,True),'inferred_other':('inferred',True,True),'scope_contract':('contextual',False,True)}
 def body(s,n):
  m=re.search(r'^define[^\n]*@'+n+r'\([^\n]*\{\n(.*?)^}',s,re.M|re.S);assert m,n;return m[1]
 rows=[]
 for arm,plugin in [('before',a.before),('after',a.after)]:
  out=a.out/(arm+'.ll');run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/'input.ll','-S','-o',out]);v=out.read_text()
  for n,(target,yes,old)in cases.items():
   inline='@'+target+'('not in body(v,n);assert inline==(yes if arm=='after'or a.before_existing_rule else old),(arm,n,body(v,n));rows.append(dict(arm=arm,case=n,inlined=inline))
   # Inlining never removes or adds source comparisons; the callee's own
   # optional NULL check may be cloned, so retain the caller's exact predicate.
   oldtests=re.findall(r'icmp (?:eq|ne) ptr ([^\n]+)',body(s,n));newtests=re.findall(r'icmp (?:eq|ne) ptr ([^\n]+)',body(v,n))
   assert all(any(t.split(', !dbg')[0]==u.split(', !dbg')[0]for u in newtests)for t in oldtests),(arm,n)
  for n in ['writer','two','typed','inferred','contextual']:run(arm+'-preserves-'+n,['llvm-diff-18',a.out/'input.ll',out,n])
  if arm=='after':
   run('repeat',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',out,'-o',a.out/'repeat.bc']);run('repeat-equal',['llvm-diff-18',out,a.out/'repeat.bc'])
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2));print('paired cases',len(rows),flush=True)
if __name__=='__main__':main()
