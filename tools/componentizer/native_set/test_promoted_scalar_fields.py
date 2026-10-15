#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One multi-field projection family, including reordered inputs and aliases."""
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
    with (out / 'commands.jsonl').open('a') as f:
        f.write(json.dumps(dict(argv=list(map(str, args)), rc=p.returncode,
                               stdout=p.stdout, stderr=p.stderr)) + '\n')
    p.check_returncode()
    return p.stdout

source = r'''
struct rec { unsigned a; unsigned b; };
__attribute__((noinline)) static unsigned generic(const struct rec *r,unsigned *output,_Bool flag) {
 unsigned first=r->a; unsigned second=r->b;
 *output+=first;
 return (first*37+second*113) ^ *output ^ (flag?0x5a5a5a5a:0);
}
__attribute__((noinline,used)) unsigned invoke(struct rec *r,unsigned *output,_Bool flag) { return generic(r,output,flag); }
'''
(out/'generic.c').write_text(source)
run('clang-18','-O1','-g','-fno-discard-value-names','-emit-llvm','-c',out/'generic.c','-o',out/'native.bc')
run('opt-18','-passes=cgscc(argpromotion)',out/'native.bc','-o',out/'source.bc')
for stem in ['native','source']:
    run('llvm-dis-18',out/(stem+'.bc'),'-o',out/(stem+'.ll'))
native, promoted = [(out/(s+'.ll')).read_text() for s in ['native','source']]
assert 'i32 %r.0.val, i32 %r.4.val' in promoted
(out/'names').write_text('generic\n')
base = 'NATIVE_FUNCTION(generic, generic, KF_DESTRUCTIVE)\n'
controls = []

def check(label, n=native, s=promoted, definition=base, accept=False):
    folder = out/label
    folder.mkdir(exist_ok=True)
    for stem, text in [('native',n),('source',s)]:
        (folder/(stem+'.ll')).write_text(text)
        run('llvm-as-18',folder/(stem+'.ll'),'-o',folder/(stem+'.bc'))
    (folder/'native.def').write_text(definition)
    rows = json.loads(run(tool,folder/'native.bc',folder/'source.bc',folder/'native.def',
                         out/'names',folder/'export.bc',folder/'fragment.def'))['entries']
    assert len(rows)==1 and (rows[0]['status']=='exported')==accept, (label, rows)
    controls.append(dict(control=label,status=rows[0]['status']))
    return folder, rows[0]

normal, row = check('ordinary', accept=True)
assert sorted((x['byte_offset'],x['input']) for x in row['projections'])==[(0,0),(4,1)]
# Equal-width inputs deliberately change positions. Only their debug value
# identities connect them to fields; instruction names and type order do not.
reverse = promoted.replace('i32 %r.0.val, i32 %r.4.val','i32 %r.4.val, i32 %r.0.val',1)
reordered, row = check('reordered', s=reverse, accept=True)
assert sorted((x['byte_offset'],x['input']) for x in row['projections'])==[(0,1),(4,0)]
check('contract', definition=base+'NATIVE_ARG(generic, 0, "nonnull")\n')
check('acquire', definition=base.replace('KF_DESTRUCTIVE','KF_ACQUIRE'))
check('release', definition=base.replace('KF_DESTRUCTIVE','KF_RELEASE'))
# Mutations retain the original debug witnesses while changing actual uses.
start = native.index('define internal fastcc i32 @generic(')
prefix, body = native[:start], native[start:]
check('volatile', n=prefix+body.replace('load i32, ptr %r','load volatile i32, ptr %r',1))
check('atomic', n=prefix+body.replace('load i32, ptr %r, align 4','load atomic i32, ptr %r monotonic, align 4',1))
check('aliased-store-before-load', n=prefix+body.replace('  %0 = load i32, ptr %r', '  store i32 13, ptr %output, align 4\n  %0 = load i32, ptr %r',1))
check('nonnull-promise', n=prefix+body.replace('ptr nocapture noundef readonly %r','ptr nocapture noundef nonnull readonly %r',1))
check('escape', n=prefix+body.replace('  ret i32','  call void @observer(ptr %r)\n  ret i32',1)+'\ndeclare void @observer(ptr)\n')
# Whole entry values are required, rather than fragments or later assignments.
local = re.search(r'  tail call void @llvm.dbg.value\(metadata i32 %r.0.val, metadata !\d+, metadata !DIExpression\(\)\), !dbg !\d+\n',promoted).group()
check('missing-witness', s=promoted.replace(local,''))
check('fragment-witness', s=promoted.replace(local,local.replace('!DIExpression()','!DIExpression(DW_OP_LLVM_fragment, 0, 16)')))
check('ambiguous-witness', s=promoted.replace(local,local+local.replace('%r.0.val','%r.4.val')))
source_start = promoted.index('define internal fastcc i32 @generic(')
check('late-witness', s=promoted[:source_start]+promoted[source_start:].replace(local,'').replace('  ret i32',local+'  ret i32',1))
# Both observations must be in the entry block, before any branch or store.
conditional = prefix+body.replace('  %0 = load i32, ptr %r',
    '  br label %observe\nobserve:\n  %0 = load i32, ptr %r',1)
check('conditional-block', n=conditional)
# No source identity is inferred from matching names with a different file.
checksums = re.findall(r'checksum: "([0-9a-f]{32})"',promoted)
assert checksums
check('different-source', s=promoted.replace(checksums[0],'0'*32))
for label, folder in [('ordinary',normal),('reordered',reordered)]:
    args = ['llvm-extract-18','--func=__ebpfos_native_loads_generic']
    if label=='ordinary': args += ['--func=invoke','--func=generic']
    run(*args,folder/'export.bc','-o',folder/'selected.bc')
    run('llc-18','-filetype=obj',folder/'selected.bc','-o',folder/'selected.o')
    if label=='reordered':
        run('llvm-objcopy-18','--redefine-sym=__ebpfos_native_loads_generic=projected_reverse',folder/'selected.o')
(out/'driver.c').write_text(r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct rec { unsigned a,b; };
extern unsigned invoke(struct rec *,unsigned *,_Bool);
extern unsigned __ebpfos_native_loads_generic(unsigned,unsigned,unsigned *,_Bool);
extern unsigned projected_reverse(unsigned,unsigned,unsigned *,_Bool);
int main(void) {
 uint64_t state=0x591e315792;
 for(unsigned i=0;i<8192;i++) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  struct rec original={(unsigned)state,(unsigned)(state>>32)}, a=original,b=original,c=original;
  unsigned ax=(unsigned)(state>>7),bx=ax,cx=ax; _Bool flag=i&1;
  unsigned *ap=i&2?&a.a:&ax,*bp=i&2?&b.a:&bx,*cp=i&2?&c.a:&cx;
  unsigned x=invoke(&a,ap,flag);
  if(x!=__ebpfos_native_loads_generic(b.a,b.b,bp,flag) || ax!=bx || memcmp(&a,&b,sizeof(a)))return 1;
  if(x!=projected_reverse(c.b,c.a,cp,flag) || ax!=cx || memcmp(&a,&c,sizeof(a)))return 2;
 }
 puts("promoted scalar fields: 16384 return/store pairs, 0 differences");return 0;
}
''')
run('clang-18','-O2','-static',out/'driver.c',normal/'selected.o',reordered/'selected.o','-o',out/'family')
(out/'controls.json').write_text(json.dumps(controls,indent=2))
print(json.dumps(dict(controls=len(controls),exports=2,refusals=len(controls)-2,pairs_per_execution=16384)))
