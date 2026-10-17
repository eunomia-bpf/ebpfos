#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One native register-forwarder family, with complete result/store comparison."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=True);commands=[]
def run(argv):
 r=subprocess.run(list(map(str,argv)),capture_output=True);commands.append(dict(argv=list(map(str,argv)),rc=r.returncode,stdout=r.stdout.decode(errors='replace'),stderr=r.stderr.decode(errors='replace')));(w/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r.stdout.decode()
(w/'unit.c').write_text('''
static __attribute__((noinline)) unsigned long original(unsigned long x,unsigned long *p){unsigned long old=*p;*p=old*13+x;return old^*p;}
unsigned long __ebpfos_native_abi_original(unsigned long x,unsigned long *p){return original(x,p);}
''')
run(['clang-18','-O1','-g','-fno-discard-value-names','-fno-pie','-emit-llvm','-c',w/'unit.c','-o',w/'before.bc'])
text=run(['llvm-dis-18',w/'before.bc','-o','-']);assert 'define internal fastcc i64 @original(' in text
base='NATIVE_FUNCTION("unit", __ebpfos_native_abi_original, KF_DESTRUCTIVE)\n'
(w/'base.def').write_text(base)
controls=[]
def check(label,s=text,definition=base,expected=0):
 source=w/(label+'.ll');source.write_text(s);d=w/(label+'.def');d.write_text(definition);out=w/(label+'.bc');report=json.loads(run([a.tool,source,d,out]));assert report['changed']==expected,(label,report);controls.append(dict(control=label,changed=report['changed'],passed=True));return out
out=check('ordinary',expected=1)
# Registration retains both the original and its typed ABI export. Source
# lookup is ambiguous, but this tool only selects distinct registered entries.
check('multiple-exports',definition='NATIVE_FUNCTION("unit", original, 0)\n'+base,expected=1)
for label,definition in [('duplicate-entry',base+base),
                         ('unknown-contract',base+'NATIVE_ARG(missing, 0, trusted)\n'),
                         ('unknown-directive',base+'NATIVE_UNKNOWN(original)\n')]:
 source=w/(label+'.ll');source.write_text(text);d=w/(label+'.def');d.write_text(definition);target=w/(label+'.bc')
 argv=list(map(str,[a.tool,source,d,target]));r=subprocess.run(argv,capture_output=True)
 commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout.decode(errors='replace'),stderr=r.stderr.decode(errors='replace')));(w/'commands.json').write_text(json.dumps(commands,indent=2))
 assert r.returncode and 'invalid native set' in r.stderr.decode() and not target.exists(),label
 controls.append(dict(control=label,changed=0,passed=True))
# Inlining must preserve the declaration, argument attributes and C entry ABI.
after=run(['llvm-dis-18',out,'-o','-'])
entry=lambda s:next(x for x in s.splitlines() if x.startswith('define ') and '@__ebpfos_native_abi_original(' in x)
assert entry(text).split(' #')[0]==entry(after).split(' #')[0]
check('idempotent',s=after)
check('unregistered',definition='NATIVE_FUNCTION(other, original, 0)\n')
check('wrong-original',definition=base.replace('__ebpfos_native_abi_original','__ebpfos_native_abi_other'))
check('unknown-prefix',s=text.replace('__ebpfos_native_abi_original','unknown_original'),definition=base.replace('__ebpfos_native_abi_original','unknown_original'))
# Extra effects cannot inherit a summary that describes only the native body.
call=next(x for x in text.splitlines() if 'call fastcc i64 @original(' in x)
check('additional-store',s=text.replace(call,'  store i64 99, ptr %p, align 8\n'+call))
check('second-call',s=text.replace(call,call+'\n'+call.replace('%call =','%extra =')))
# Compile both native implementations with independent internal callee copies.
for name,ir,symbol in [('before',w/'before.bc','reference'),('after',out,'candidate')]:
 run(['llc-18','-filetype=obj',ir,'-o',w/(name+'.o')]);run(['llvm-objcopy-18','--redefine-sym=__ebpfos_native_abi_original='+symbol,w/(name+'.o')])
(w/'driver.c').write_text('''#include <stdio.h>
#include <string.h>
unsigned long reference(unsigned long,unsigned long *),candidate(unsigned long,unsigned long *);
struct state {unsigned long x,y;};
int main(void){for(unsigned long i=0;i<16384;i++){struct state a={i*7,i*13},b=a;unsigned long *ap=i&1?&a.x:&a.y,*bp=i&1?&b.x:&b.y;unsigned long x=reference(i*11,ap),y=candidate(i*11,bp);if(x!=y||memcmp(&a,&b,sizeof(a)))return 1;}puts("register forwarders: 16384 complete return/state pairs, 0 differences");return 0;}
''')
run(['clang-18','-O2','-static',w/'driver.c',w/'before.o',w/'after.o','-o',w/'family'])
assert run([w/'family']).strip()=='register forwarders: 16384 complete return/state pairs, 0 differences'
(w/'controls.json').write_text(json.dumps(controls,indent=2));print(json.dumps(dict(controls=len(controls),pairs=16384,differences=0)))
