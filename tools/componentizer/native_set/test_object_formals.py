#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One fixed-object family: real native bodies, calls, full result and state."""
from pathlib import Path
import argparse,json,subprocess
p=argparse.ArgumentParser();p.add_argument('--producer',type=Path,required=True);p.add_argument('--consumer',type=Path,required=True);p.add_argument('--pahole',type=Path,required=True);p.add_argument('--var-tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out;w.mkdir(parents=True,exist_ok=True);commands=[]
def run(argv):
 r=subprocess.run(list(map(str,argv)),capture_output=True);commands.append(dict(argv=list(map(str,argv)),rc=r.returncode,stdout=r.stdout.decode(errors='replace'),stderr=r.stderr.decode(errors='replace')));(w/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r
source='''struct state { unsigned long x,y; void *unused; };
struct state fixed;
LINK __attribute__((noinline)) unsigned long operation(struct state *p,unsigned long x) {p->x^=x;p->y+=p->x*13+17;return p->x+p->y;}
unsigned long CALLER(unsigned long x){return operation(&fixed,x);}
'''
def compile(label,link,caller,text=source):
 (w/'unit.c').write_text(text.replace('LINK',link).replace('CALLER',caller));out=w/(label+'.bc');run(['clang-18','-O2','-g','-fno-pie','-fno-stack-protector','-emit-llvm','-c',w/'unit.c','-o',out]);return out
native=compile('native','','reference');src=compile('source','static','candidate')
(w/'base.def').write_text('NATIVE_FUNCTION(operation, operation, KF_DESTRUCTIVE)\n')
def encode(ir,label):
 run(['llc-18','-filetype=obj',ir,'-o',w/(label+'.o')]);out=w/(label+'.btf');run([a.pahole,'-j1','--btf_features=encode_force,var,global_var,optimized_func,consistent_func','--btf_encode_detached='+str(out),w/(label+'.o')]);complete=w/(label+'-var.btf');run([a.var_tool,ir,out,complete,'fixed']);return complete
btf=encode(native,'base')
def produce(n,s,types=btf,definition=None,label='positive'):
 d=w/(label+'.def');d.write_text((definition or (w/'base.def').read_text()));out=w/(label+'.bc');fragment=w/(label+'-fragment.def');r=run([a.producer,n,s,types,d,out,fragment]);return json.loads(r.stdout),out,fragment
report,out,fragment=produce(native,src);assert report['exported']==1,report
run([a.consumer,'--audit',out]);encoded=encode(out,'encoded');(w/'full.def').write_text((w/'base.def').read_text()+fragment.read_text())
r=run([a.consumer,src,encoded,w/'full.def',w/'rewritten.bc']);assert 'restored_calls=1' in r.stdout.decode(),r.stdout
rows=[dict(control='complete fixed-object body and source binding',passed=True)]
# Real prepared source carries this scalar analysis fact. It changes no ABI;
# unknown parameter annotations must still fail closed.
text=run(['llvm-dis-18',src,'-o','-']).stdout.decode()
for label,attribute,expected in [('numeric-analysis','ebpfos.numeric.graph"="numeric',1),
                                 ('unknown-attribute','unknown.contract"="yes',0)]:
    annotated=w/(label+'.ll')
    annotated.write_text(text.replace('@operation(i64 noundef',
        '@operation(i64 noundef "'+attribute+'"'))
    r=run([a.consumer,annotated,encoded,w/'full.def',w/(label+'.bc')])
    assert 'restored_calls='+str(expected) in r.stdout.decode(),r.stdout
    rows.append(dict(control=label,passed=True))
for label,n,s,definition in [
 ('native-nonzero',compile('native-nonzero','','reference',source.replace('struct state fixed;','struct state fixed={1};')),src,None),
 ('source-nonzero',native,compile('source-nonzero','static','candidate',source.replace('struct state fixed;','struct state fixed={1};')),None),
 ('changed-pointer-cell',native,compile('source-cell','static','candidate',source.replace('unsigned long x,y; void *unused;','unsigned long x; void *unused; unsigned long y;')),None),
 ('changed-extent',native,compile('source-extent','static','candidate',source.replace('void *unused;','void *unused; unsigned long extra;')),None),
 ('acquire-contract',native,src,'NATIVE_FUNCTION(operation, operation, KF_ACQUIRE)\n'),
 ('parameter-contract',native,src,(w/'base.def').read_text()+'NATIVE_ARG(operation, 0, "__nonnull")\n')]:
 report,_,_=produce(n,s,definition=definition,label=label);assert report['exported']==0,(label,report);rows.append(dict(control=label,passed=True))
# A consumer sees the same names/extent but a different cell interpretation.
bad=compile('consumer-bad-cell','static','candidate',source.replace('unsigned long x,y; void *unused;','unsigned long x; void *unused; unsigned long y;'))
r=run([a.consumer,bad,encoded,w/'full.def',w/'consumer-refused.bc']);assert 'restored_calls=0' in r.stdout.decode();rows.append(dict(control='registered entry refuses same-extent wrong pointer placement',passed=True))
# The helper renames only aliases that passed ordinary BTF physical matching;
# production NativeSet performs the complete registered import after this join.
(w/'driver.c').write_text('''#include <stdio.h>
#include <string.h>
struct state {unsigned long x,y;void *unused;}; extern struct state fixed;
unsigned long reference(unsigned long),candidate(unsigned long);
int main(void){for(unsigned long i=0;i<16384;i++){struct state initial={i,i*7,0},before,after;fixed=initial;unsigned long x=reference(i*11);before=fixed;fixed=initial;unsigned long y=candidate(i*11);after=fixed;if(x!=y||memcmp(&before,&after,sizeof(before)))return 1;}puts("fixed object: 16384 complete return/state pairs, 0 differences");}
''')
run(['clang-18','-O2','-flto','-fuse-ld=lld-18','-static','-no-pie',out,w/'rewritten.bc',w/'driver.c','-o',w/'family']);r=run([w/'family']);assert r.stdout.decode().strip()=='fixed object: 16384 complete return/state pairs, 0 differences',r.stdout;(w/'controls.json').write_text(json.dumps(rows,indent=2));print(json.dumps(dict(controls=len(rows),pairs=16384,differences=0)))
