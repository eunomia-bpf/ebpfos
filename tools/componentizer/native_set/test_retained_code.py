#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One retained-code family; expiring dependencies must remain unavailable."""
from pathlib import Path
import json
import re
import subprocess
import sys

tool,out=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
def run(*args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
 with (out/'commands.jsonl').open('a') as f:
  f.write(json.dumps(dict(argv=list(map(str,args)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 p.check_returncode();return p.stdout

(out/'family.c').write_text(r'''
static unsigned state;
__attribute__((noinline)) unsigned live(unsigned x,unsigned *output) {
 state+=x; *output+=state; return *output*37+11;
}
__attribute__((section(".init.text"),noinline)) unsigned generic(unsigned x,unsigned *output) {
 unsigned snapshot=state; return live(x,output)^snapshot;
}
''')
run('clang-18','-O1','-g','-fno-discard-value-names','-emit-llvm','-c',out/'family.c','-o',out/'native.bc')
native=run('llvm-dis-18',out/'native.bc','-o','-');controls=[]
base='NATIVE_FUNCTION(generic, generic, KF_DESTRUCTIVE)\n'
def check(label,ir=native,definition=base,accept=False):
 folder=out/label;folder.mkdir(exist_ok=True)
 (folder/'native.ll').write_text(ir);(folder/'requests.def').write_text(definition)
 row=json.loads(run(tool,folder/'native.ll',folder/'requests.def',folder/'export.bc',folder/'exports.def'))['entries'][0]
 assert (row['status']=='exported')==accept,(label,row)
 controls.append(dict(control=label,status=row['status'],reason=row.get('reason','')))
 return folder

normal=check('live-dependencies',accept=True)
check('exit-body',ir=native.replace('section ".init.text"','section ".exit.text"'),accept=True)
contract=check('unchanged-parameter-contract',definition=base+'NATIVE_ARG(generic, 1, "nonnull")\n',accept=True)
assert 'NATIVE_ARG(__ebpfos_native_live_generic, 1, "nonnull")' in (contract/'exports.def').read_text()
check('already-live',ir=native.replace('section ".init.text"','section ".text.generic"'))
check('expired-data',ir=native.replace('global i32 0, align 4','global i32 0, section ".init.data", align 4'))
check('exit-data',ir=native.replace('global i32 0, align 4','global i32 0, section ".exit.data", align 4'))
check('discard-data',ir=native.replace('global i32 0, align 4','global i32 0, section ".discard.data", align 4'))
check('unknown-data',ir=native.replace('internal unnamed_addr global i32 0, align 4','external global i32'))
live_line=re.search(r'^define .*@live\(.*$',native,re.M)[0]
for section in ['.init.text','.exit.text']:
 check('callee-'+section[1:],ir=native.replace(live_line,live_line.replace(' !dbg',' section "'+section+'" !dbg')))
check('fastcc',ir=native.replace('define dso_local i32 @generic','define dso_local fastcc i32 @generic'))
check('varargs',ir=native.replace('ptr nocapture noundef %output)','ptr nocapture noundef %output, ...)'))
check('missing-source-interface',ir=re.sub(r'(@generic\([^\n]+) !dbg !\d+ \{',r'\1 {',native))
check('special-parameter-convention',ir=native.replace('ptr nocapture noundef %output','ptr byval(i32) nocapture noundef %output'))
check('missing-value-witness',ir=re.sub(r'  tail call void @llvm.dbg.value\(metadata ptr %output,.*\n','',native))
check('changed-scalar-width',ir=native.replace('name: "unsigned int", size: 32','name: "unsigned int", size: 64'))
ir=native;at=ir.index('entry:',ir.index('define dso_local i32 @generic'))+len('entry:')
check('assembly-dependency',ir=ir[:at]+'\n  call void asm sideeffect "", ""()\n'+ir[at:])
check('nonlocal-write',ir=ir[:at]+'\n  store i32 17, ptr %output\n'+ir[at:])
# Data can hide an expiring address in a nested constant. It is still an
# executable dependency even though the instruction only mentions live data.
for section in ['.init.data','.exit.data']:
 ir=native+'\n@dead = global i32 0, section "'+section+'"\n@holder = global { ptr } { ptr @dead }\n'
 at=ir.index('entry:',ir.index('define dso_local i32 @generic'))+len('entry:')
 ir=ir[:at]+'\n  %deadaddr = load ptr, ptr @holder\n'+ir[at:]
 check('nested-initializer-'+section[1:],ir=ir)
run('llvm-diff-18',out/'native.bc',normal/'export.bc','generic','live')
run('llc-18','-filetype=obj',normal/'export.bc','-o',out/'both.o')
# Two independent state cells and identical live callees let the complete
# store/return observations be compared, including integer overflow.
run('llvm-extract-18','--func=generic','--func=live','--glob=state',out/'native.bc','-o',out/'original.bc')
run('llvm-extract-18','--func=__ebpfos_native_live_generic','--func=live','--glob=state',normal/'export.bc','-o',out/'retained.bc')
for stem in ['original','retained']:
 run('llc-18','-filetype=obj',out/(stem+'.bc'),'-o',out/(stem+'.o'))
run('llvm-objcopy-18','--redefine-sym=live=retained_live','--redefine-sym=state=retained_state',out/'retained.o')
(out/'driver.c').write_text(r'''
#include <stdint.h>
#include <stdio.h>
extern unsigned generic(unsigned,unsigned *);
extern unsigned __ebpfos_native_live_generic(unsigned,unsigned *);
int main(void) {
 uint64_t state=0x675213443;
 for(unsigned i=0;i<16384;i++) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  unsigned a=(unsigned)(state>>32),b=a;
  unsigned x=generic((unsigned)state,&a),y=__ebpfos_native_live_generic((unsigned)state,&b);
  if(x!=y || a!=b)return 1;
 }
 puts("retained code: 16384 complete return/store pairs, 0 differences");return 0;
}
''')
run('clang-18','-O2','-static',out/'driver.c',out/'original.o',out/'retained.o','-o',out/'family')
run(out/'family')
(out/'controls.json').write_text(json.dumps(controls,indent=2))
print(json.dumps(dict(controls=len(controls),pairs_per_execution=16384)))
