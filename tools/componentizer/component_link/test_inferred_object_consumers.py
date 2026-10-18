#!/usr/bin/env python3
"""Retained inferred object consumers keep their real access obligations."""
from pathlib import Path
import argparse,gzip,json,re,subprocess

def main():
 p=argparse.ArgumentParser(__doc__)
 for k in ['before','after','out']:p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  q=subprocess.run(list(map(str,args)),capture_output=True);commands.append(dict(label=label,argv=list(map(str,args)),rc=q.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode();return q.stdout.decode()
 source='''struct cell { unsigned value; struct cell *next; };
#define T __attribute__((btf_decl_tag("arg:trusted")))
#define U __attribute__((btf_decl_tag("arg:untrusted")))
#define Q __attribute__((btf_decl_tag("arg:nullable")))
#define N __attribute__((noinline))
N unsigned inferred(struct cell *p T Q) { return p ? ++p->value : 0; }
N unsigned reader(struct cell *p U Q) { return p ? p->value : 0; }
N unsigned explicit_source(struct cell *p T Q) { return p ? ++p->value : 0; }
N unsigned absent_role(struct cell *p T Q) { return p ? ++p->value : 0; }
N unsigned inferred_qualified(struct cell __attribute__((btf_type_tag("rcu"))) *p T Q) { return p ? p->value : 0; }
unsigned loaded(struct cell *p) { return inferred(p->next); }
unsigned read_loaded(struct cell *p) { return reader(p->next); }
unsigned explicit_contract(struct cell *p) { return explicit_source(p->next); }
unsigned direct(struct cell *p T) { return inferred(p); }
unsigned undescribed(struct cell *p) { return inferred(p->next); }
unsigned integer_address(unsigned long p) { return inferred((struct cell *)p); }
unsigned no_role(struct cell *p) { return absent_role(p->next); }
unsigned qualified(struct cell *p) { return inferred_qualified(p->next); }
'''
 (a.out/'source.c').write_text(source);run('compile',['clang-18','-O1','-g','-target','bpf','-fno-discard-value-names','-fno-optimize-sibling-calls','-S','-emit-llvm',a.out/'source.c','-o',a.out/'source.ll'])
 text=(a.out/'source.ll').read_text()
 for name in ['inferred','reader','inferred_qualified']:
  text,n=re.subn(r'(^define[^\n]*@'+name+r'\(ptr)([^,\)]*)',lambda m:m[1]+' "ebpfos.typed.object"'+m[2],text,flags=re.M);assert n==1
 # This is the compiler's existing nominal-description shape, not a trust fact.
 text=re.sub(r'(^\s*%[^\n]*= load ptr[^\n]*)$',r'\1, !ebpfos.btf.pointee !999999',text,flags=re.M)
 m=re.search(r'^define[^\n]*@undescribed\([^\n]*\{\n(.*?)^}',text,re.M|re.S);assert m
 text=text[:m.start()]+m[0].replace(', !ebpfos.btf.pointee !999999','')+text[m.end():]
 text+='\n!999999 = !{i32 7, i64 0}\n';(a.out/'input.ll').write_text(text)
 expected={'loaded':True,'read_loaded':True,'explicit_contract':False,'direct':False,'undescribed':False,'integer_address':False,'no_role':False,'qualified':False};records=[]
 for arm,plugin in [('before',a.before),('after',a.after)]:
  output=a.out/(arm+'.ll');run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/'input.ll','-S','-o',output]);result=output.read_text()
  for name,eligible in expected.items():
   m=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',result,re.M|re.S);assert m
   input_body=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',text,re.M|re.S)[1];callee=next(x for x in re.findall(r'call[^\n]*@([^ (]+)',input_body)if not x.startswith('llvm.'));inlined='@'+callee+'('not in m[1];assert inlined==(arm=='after'and eligible),(arm,name,m[1]);records.append(dict(arm=arm,case=name,inlined=inlined))
  for name in ['inferred','reader','explicit_source','absent_role','inferred_qualified']:run(arm+'-'+name,['llvm-diff-18',a.out/'input.ll',output,name])
  if arm=='after':
   run('repeat',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',output,'-o',a.out/'repeat.bc']);run('idempotent',['llvm-diff-18',output,a.out/'repeat.bc'])
 (a.out/'summary.json').write_text(json.dumps(records,indent=2)+'\n');print(json.dumps(dict(paired_cases=len(records),source_bodies_preserved=10,idempotent=True)))
if __name__=='__main__':main()
