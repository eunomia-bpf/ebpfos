#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One promoted pointer-field family; actual caller cells prove positions."""
import json
from pathlib import Path
import re
import resource
import subprocess
import sys

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
tool, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)

def run(*args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True)
    with (out/'commands.jsonl').open('a') as f:
        f.write(json.dumps(dict(argv=list(map(str,args)),rc=p.returncode,
                               stdout=p.stdout,stderr=p.stderr))+'\n')
    p.check_returncode()
    return p.stdout

(out/'generic.c').write_text(r'''
struct rec { unsigned *a; unsigned *b; };
struct outer { unsigned tag; struct rec value; };
__attribute__((noinline)) static unsigned generic(const struct rec *r,unsigned *output,_Bool flag) {
 unsigned *first=r->a; unsigned *second=r->b;
 *output+=13;
 return (first?*first*37:0)+(second?*second*113:0)+*output+(flag?0x5a5a5a5a:0);
}
__attribute__((noinline,used)) unsigned invoke(struct rec *r,unsigned *output,_Bool flag) { return generic(r,output,flag); }
__attribute__((noinline)) unsigned invoke_nested(struct outer *o,unsigned *output,_Bool flag) { return generic(&o->value,output,flag); }
''')
run('clang-18','-O1','-g','-fno-discard-value-names','-emit-llvm','-c',out/'generic.c','-o',out/'native.bc')
run('opt-18','-passes=cgscc(argpromotion)',out/'native.bc','-o',out/'source.bc')
for stem in ['native','source']:
    run('llvm-dis-18',out/(stem+'.bc'),'-o',out/(stem+'.ll'))
native,promoted=[(out/(s+'.ll')).read_text() for s in ['native','source']]
assert 'ptr %r.0.val, ptr %r.8.val' in promoted
base='NATIVE_FUNCTION(generic, generic, KF_DESTRUCTIVE)\n'
(out/'names').write_text('generic\n')
controls=[]

def check(label,n=native,s=promoted,definition=base,accept=False):
    folder=out/label;folder.mkdir(exist_ok=True)
    for stem,text in [('native',n),('source',s)]:
        (folder/(stem+'.ll')).write_text(text)
        run('llvm-as-18',folder/(stem+'.ll'),'-o',folder/(stem+'.bc'))
    (folder/'native.def').write_text(definition)
    rows=json.loads(run(tool,folder/'native.bc',folder/'source.bc',folder/'native.def',
                        out/'names',folder/'export.bc',folder/'fragment.def'))['entries']
    assert len(rows)==1 and (rows[0]['status']=='exported')==accept,(label,rows)
    controls.append(dict(control=label,status=rows[0]['status']))
    return folder,rows[0]

normal,row=check('ordinary',accept=True)
assert sorted((x['byte_offset'],x['input'],x['pointer']) for x in row['projections'])==[(0,0,True),(8,1,True)]
# Every caller includes the reassociated parent-record GEP. An incorrect
# containing layout or offset cannot establish this nested cell identity.
short_outer,changes=re.subn(r'(name: "outer",[^\n]*?)size: 192',r'\g<1>size: 64',promoted)
assert changes==1
check('nested-wrong-record-size',s=short_outer)
check('nested-union',s=promoted.replace('tag: DW_TAG_structure_type, name: "outer"',
      'tag: DW_TAG_union_type, name: "outer"'))
# The two pointers have identical types. Swap both the interface and real
# caller operands; only exact source cells identify the changed positions.
reverse=promoted.replace('ptr %r.0.val, ptr %r.8.val','ptr %r.8.val, ptr %r.0.val',1)
reverse=reverse.replace('@generic(ptr %r.val, ptr %r.val1,','@generic(ptr %r.val1, ptr %r.val,',1)
reverse=reverse.replace('@generic(ptr %value.val, ptr %value.val1,',
                        '@generic(ptr %value.val1, ptr %value.val,',1)
reordered,row=check('reordered',s=reverse,accept=True)
assert sorted((x['byte_offset'],x['input']) for x in row['projections'])==[(0,1),(8,0)]
# Whole local descriptions may disappear after promotion. Caller loads still
# identify both inputs; no guessed local name or argument position is needed.
without_locals=re.sub(r'  tail call void @llvm.dbg.value\(metadata ptr %r\.[08].val,.*\n','',promoted)
check('no-promoted-local-witness',s=without_locals,accept=True)
# Existing checked C exports rename their debug scope. Match the complete
# source prototype through that explicit registration, retaining every cell
# observation check; do not reconstruct the enclosing pointer and reload it.
registered=native.replace('fastcc i32 @generic(', 'ccc i32 @registered_generic(')
registered=registered.replace('name: "generic",', 'name: "registered_generic",')
registration=base.replace(', generic,', ', registered_generic,')
registered_case,_=check('registered-C-source-identity',n=registered,definition=registration,accept=True)
check('registered-C-wrong-native-scope',n=registered.replace('name: "registered_generic",',
      'name: "unrelated",'),definition=registration)
check('registered-C-wrong-source-scope',n=registered,s=promoted.replace('name: "generic",',
      'name: "unrelated",'),definition=registration)
check('registered-C-changed-source-prototype',n=registered,
      s=promoted.replace('name: "unsigned int", size: 32', 'name: "unsigned int", size: 64'),
      definition=registration)
check('contract',definition=base+'NATIVE_ARG(generic, 0, "nonnull")\n')
check('acquire',definition=base.replace('KF_DESTRUCTIVE','KF_ACQUIRE'))
check('release',definition=base.replace('KF_DESTRUCTIVE','KF_RELEASE'))
start=native.index('define internal fastcc i32 @generic(')
prefix,body=native[:start],native[start:]
check('debug-kill-value',n=prefix+body.replace('metadata ptr %output,','metadata !{},',1),s=native)
check('load-result-contract',n=prefix+body.replace('load ptr, ptr %r, align 8','load ptr, ptr %r, align 8, !nonnull !999',1)+'\n!999 = !{}\n')
check('native-volatile',n=prefix+body.replace('load ptr, ptr %r','load volatile ptr, ptr %r',1))
check('native-atomic',n=prefix+body.replace('load ptr, ptr %r, align 8','load atomic ptr, ptr %r monotonic, align 8',1))
check('native-aliased-store',n=prefix+body.replace('  %0 = load ptr, ptr %r','  store i32 7, ptr %output, align 4\n  %0 = load ptr, ptr %r',1))
check('native-escape',n=prefix+body.replace('  ret i32','  call void @observer(ptr %r)\n  ret i32',1)+'\ndeclare void @observer(ptr)\n')
check('native-conditional',n=prefix+body.replace('  %0 = load ptr, ptr %r','  br label %observe\nobserve:\n  %0 = load ptr, ptr %r',1).replace('%entry','%observe'))
check('native-nonnull-promise',n=prefix+body.replace('ptr nocapture noundef readonly %r','ptr nocapture noundef nonnull readonly %r',1))
check('caller-volatile',s=promoted.replace('load ptr, ptr %r','load volatile ptr, ptr %r',1))
check('caller-atomic',s=promoted.replace('load ptr, ptr %r, align 8','load atomic ptr, ptr %r monotonic, align 8',1))
check('caller-unknown-pointer',s=promoted.replace('@generic(ptr %r.val,','@generic(ptr %output,',1))
check('caller-null',s=promoted.replace('@generic(ptr %r.val,','@generic(ptr null,',1))
check('caller-duplicate-cell',s=promoted.replace('@generic(ptr %r.val, ptr %r.val1,','@generic(ptr %r.val, ptr %r.val,',1))
check('caller-wrong-offset',s=promoted.replace('getelementptr i8, ptr %r, i64 8','getelementptr i8, ptr %r, i64 4',1))
# Retain every actual caller, including a newly escaping or contradictory one.
check('escaping-function',s=promoted.replace('@llvm.compiler.used = appending global [1 x ptr] [ptr @invoke]',
    '@llvm.compiler.used = appending global [2 x ptr] [ptr @invoke, ptr @generic]'))
extra='\ndefine i32 @unknown(ptr %p, ptr %output) { %v = call fastcc i32 @generic(ptr %p, ptr %p, ptr %output, i1 false) ret i32 %v }\n'
check('second-unknown-caller',s=promoted+extra)
# Match the complete source graph, not just a pointer width or record name.
check('changed-record-member',s=promoted.replace('name: "a", scope:','name: "different", scope:',1))
check('changed-pointee',s=promoted.replace('name: "unsigned int", size: 32','name: "unsigned int", size: 64',1))
checksum=re.search(r'checksum: "([0-9a-f]{32})"',promoted)[1]
check('changed-source',s=promoted.replace(checksum,'0'*32))
for label,folder in [('ordinary',normal),('reordered',reordered),('registered',registered_case)]:
    symbol='__ebpfos_native_loads_registered_generic' if label=='registered' else '__ebpfos_native_loads_generic'
    args=['llvm-extract-18','--func='+symbol]
    if label=='ordinary':args+=['--func=invoke','--func=invoke_nested','--func=generic']
    run(*args,folder/'export.bc','-o',folder/'selected.bc')
    run('llc-18','-filetype=obj',folder/'selected.bc','-o',folder/'selected.o')
    if label=='reordered':run('llvm-objcopy-18','--redefine-sym=__ebpfos_native_loads_generic=projected_reverse',folder/'selected.o')
    if label=='registered':run('llvm-objcopy-18','--redefine-sym='+symbol+'=projected_registered',folder/'selected.o')
(out/'driver.c').write_text(r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct rec { unsigned *a,*b; };
struct outer { unsigned tag; struct rec value; };
extern unsigned invoke(struct rec *,unsigned *,_Bool);
extern unsigned invoke_nested(struct outer *,unsigned *,_Bool);
extern unsigned __ebpfos_native_loads_generic(unsigned *,unsigned *,unsigned *,_Bool);
extern unsigned projected_reverse(unsigned *,unsigned *,unsigned *,_Bool);
extern unsigned projected_registered(unsigned *,unsigned *,unsigned *,_Bool);
int main(void) {
 uint64_t state=0x591e315792;
 for(unsigned i=0;i<8192;i++) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  unsigned a[3]={(unsigned)state,(unsigned)(state>>32),(unsigned)(state>>7)},b[3],c[3],d[3];
  memcpy(b,a,sizeof(a));memcpy(c,a,sizeof(a));memcpy(d,a,sizeof(a));
  unsigned ai=i%3,bi=(i/3)%3,oi=(i/9)%3;_Bool flag=i&1;
  struct rec ar={i&2?&a[ai]:0,i&4?&a[bi]:0},br={i&2?&b[ai]:0,i&4?&b[bi]:0},cr={i&2?&c[ai]:0,i&4?&c[bi]:0};
  struct rec dr={i&2?&d[ai]:0,i&4?&d[bi]:0};
  struct outer ao={i,ar};
  unsigned x=i&8?invoke_nested(&ao,&a[oi],flag):invoke(&ar,&a[oi],flag);
  if(x!=__ebpfos_native_loads_generic(br.a,br.b,&b[oi],flag) || memcmp(a,b,sizeof(a)))return 1;
  if(x!=projected_reverse(cr.b,cr.a,&c[oi],flag) || memcmp(a,c,sizeof(a)))return 2;
  if(x!=projected_registered(dr.a,dr.b,&d[oi],flag) || memcmp(a,d,sizeof(a)))return 3;
 }
 puts("promoted pointer fields: 24576 return/store pairs, 0 differences");return 0;
}
''')
run('clang-18','-O2','-static',out/'driver.c',normal/'selected.o',reordered/'selected.o',
    registered_case/'selected.o','-o',out/'family')
(out/'controls.json').write_text(json.dumps(controls,indent=2))
print(json.dumps(dict(controls=len(controls),exports=4,refusals=len(controls)-4,pairs_per_execution=24576)))
