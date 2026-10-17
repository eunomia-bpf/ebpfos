#!/usr/bin/env python3
"""Explicit NULL checks preserve memory contracts when inlining needs a guard."""
from pathlib import Path
import argparse,gzip,json,os,re,subprocess
p=argparse.ArgumentParser(description=__doc__)
for k in ['plugin','input','bindings','image','out']:p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve()))
def run(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True,env=env);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode();return q.stdout.decode()
run('join',['llvm-link-18',a.bindings,a.input,'-o',a.out/'input.bc']);run('guards',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/'input.bc','-S','-o',a.out/'after.ll']);s=(a.out/'after.ll').read_text();rows=[]
def body(n):
 m=re.search(r'^define[^\n]*@'+n+r'\([^\n]*\{\n(.*?)^}',s,re.M|re.S);assert m,n;return m[1]
for n,target in {'unchecked':'writer','assumed':'writer','stale':'writer','partial':'writer','nullable_input':'writer','nonnull_other':'two','unchecked_other':'two','ephemeral':'writer'}.items():
 b=body(n);assert '@'+target+'('not in b,n;assert re.search(r'%memory.contract.null\S* = icmp eq ptr',b),n;rows.append(dict(case=n,inlined=True,explicit_check=True))
for n in ['guarded','returned','selected','each_arm','checked_input','guarded_input','inferred_other']:
 assert 'memory.contract.null'not in body(n),n;rows.append(dict(case=n,explicit_check=False,source_proof_reused=True))
for n,target in [('typed_other','typed'),('scope_contract','contextual')]:assert '@'+target+'('in body(n),n;rows.append(dict(case=n,contract_retained=True))
assert '.ebpfos.exceptions'in s and 'asm_exc_invalid_op'in s
# New terminal edges invalidate optimization promises through source callers.
for n in ['unchecked','ephemeral','ephemeral_helper']:
 definition=next(l for l in s.splitlines()if l.startswith('define ')and '@'+n+'('in l);idx=re.search(r'#(\d+)',definition);attrs=dict(re.findall(r'^attributes #(\d+) = (.*)$',s,re.M));assert not idx or all(t not in attrs[idx[1]]for t in ['willreturn','speculatable','memory(none)']),n
run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/'after.ll','-o',a.out/'repeat.bc']);run('repeat-equal',['llvm-diff-18',a.out/'after.ll',a.out/'repeat.bc']);(a.out/'summary.json').write_text(json.dumps(rows,indent=2));print('guard controls',len(rows),flush=True)
