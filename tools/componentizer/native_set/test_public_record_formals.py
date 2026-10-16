#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One fixed public C word-record ABI family, with modified stack homes."""
from pathlib import Path
import json
import re
import resource
import subprocess
import sys

resource.setrlimit(resource.RLIMIT_CORE,(0,0))
tool,out=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
def run(*argv):
 p=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 with (out/'commands.jsonl').open('a') as f:f.write(json.dumps(dict(argv=list(map(str,argv)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 p.check_returncode();return p.stdout

source=r'''
struct word { unsigned long bits[1]; };
extern void mutate(struct word *);
__attribute__((noinline)) unsigned long generic(unsigned long seed, struct word first, unsigned long *output, struct word second) {
 first.bits[0]|=8; second.bits[0]^=0x125;
 mutate(&first); mutate(&second);
 *output+=first.bits[0];
 return (*output ^ seed)+second.bits[0];
}
'''
(out/'generic.c').write_text(source)
# LTO keeps address-based formal declarations while the first stored values
# have already changed. No incoming whole-value debug witness is synthesized.
run('clang-18','-O2','-g','-flto','-fno-discard-value-names','-emit-llvm','-c',out/'generic.c','-o',out/'native.bc')
run('opt-18','-passes=verify',out/'native.bc','-o',out/'normalized.bc')
native=run('llvm-dis-18',out/'normalized.bc','-o','-');(out/'native.ll').write_text(native)
assert '@llvm.dbg.declare(metadata ptr %first,' in native
assert 'metadata i64 %first.coerce,' not in native
base='NATIVE_FUNCTION(generic, generic, KF_DESTRUCTIVE)\n';(out/'names').write_text('generic\n');controls=[]
def check(label,ir=native,definition=base,accept=False):
 folder=out/label;folder.mkdir(exist_ok=True);(folder/'native.ll').write_text(ir);(folder/'native.def').write_text(definition)
 rows=json.loads(run(tool,folder/'native.ll',folder/'native.def',out/'names',folder/'export.bc',folder/'fragment.def'))['entries']
 assert len(rows)==1 and (rows[0]['status']=='exported')==accept,(label,rows)
 controls.append(dict(control=label,status=rows[0]['status']))
 return folder
normal=check('ordinary-two-records',accept=True)
(out/'typedef.c').write_text(source.replace('struct word { unsigned long bits[1]; };','typedef unsigned long element; struct word { element bits[1]; };'))
run('clang-18','-O2','-g','-flto','-fno-discard-value-names','-emit-llvm','-c',out/'typedef.c','-o',out/'typedef.bc')
check('typedef-array-element',ir=run('llvm-dis-18',out/'typedef.bc','-o','-'),accept=True)
check('modified-stack-contents',ir=native.replace('or i64 %first.coerce, 8','or i64 %first.coerce, 127'),accept=True)
check('private-linkage',ir=native.replace('define dso_local','define internal',1))
check('local-source-interface',ir=native.replace('spFlags: DISPFlagDefinition','spFlags: DISPFlagLocalToUnit | DISPFlagDefinition',1))
check('fastcc',ir=native.replace('define dso_local i64','define dso_local fastcc i64',1))
check('other-C-ABI',ir=native.replace('x86_64-pc-linux-gnu','x86_64-pc-windows-msvc'))
check('other-language',ir=native.replace('DW_LANG_C11','DW_LANG_C_plus_plus_14'))
check('big-endian',ir=native.replace('target datalayout = "e-','target datalayout = "E-'))
first=re.search(r'  call void @llvm.dbg.declare\(metadata ptr %first,.*\n',native)[0]
check('missing-formal-home',ir=native.replace(first,''))
check('partial-address-description',ir=native.replace(first,first.replace('!DIExpression()','!DIExpression(DW_OP_plus_uconst, 1)')))
check('caller-owned-address',ir=native.replace(first,first.replace('metadata ptr %first,','metadata ptr %output,')))
check('oversized-home',ir=native.replace('%first = alloca %struct.word,','%first = alloca [2 x i64],',1))
check('multiple-homes',ir=native.replace('%first = alloca %struct.word,','%first = alloca %struct.word, i64 2,',1))
check('position-conflict',ir=native.replace('name: "seed", arg: 1','name: "seed", arg: 4',1))
check('record-width-mismatch',ir=native.replace('size: 64, elements:','size: 32, elements:',1))
check('record-contract',definition=base+'NATIVE_ARG(generic, 1, "__scalar")\n')
check('record-union',ir=native.replace('tag: DW_TAG_structure_type, name: "word"','tag: DW_TAG_union_type, name: "word"',1))
check('varargs',ir=native.replace('i64 %second.coerce) local_unnamed_addr','i64 %second.coerce, ...) local_unnamed_addr',1))
check('special-parameter-convention',ir=native.replace('ptr nocapture noundef %output','ptr byval(i64) nocapture noundef %output',1))
# A same-sized integer-looking debug record is insufficient if SysV would
# classify its packed unaligned member as MEMORY rather than INTEGER.
record=re.search(r'!(\d+) = distinct !DICompositeType\(tag: DW_TAG_structure_type, name: "word".*elements: !(\d+)\)',native)
assert record
packed=native.replace('elements: !'+record[2]+')','elements: !900)',1)+f'''
!900 = !{{!901, !902, !903}}
!901 = !DIDerivedType(tag: DW_TAG_member, name: "lead", scope: !{record[1]}, baseType: !904, size: 8)
!902 = !DIDerivedType(tag: DW_TAG_member, name: "middle", scope: !{record[1]}, baseType: !905, size: 32, offset: 8)
!903 = !DIDerivedType(tag: DW_TAG_member, name: "tail", scope: !{record[1]}, baseType: !906, size: 24, offset: 40)
!904 = !DIBasicType(name: "unsigned char", size: 8, encoding: DW_ATE_unsigned_char)
!905 = !DIBasicType(name: "unsigned int", size: 32, encoding: DW_ATE_unsigned)
!906 = !DICompositeType(tag: DW_TAG_array_type, baseType: !904, size: 24, elements: !907)
!907 = !{{!908}}
!908 = !DISubrange(count: 3)
'''
check('unaligned-integer-member',ir=packed)
# The original function must remain a real definition; the generated entry
# clones its existing instructions and can be called through the integer ABI.
run('llvm-diff-18',out/'native.bc',normal/'export.bc','generic')
run('llc-18','-filetype=obj',normal/'export.bc','-o',out/'native.o')
(out/'driver.c').write_text(r'''
#include <stdint.h>
#include <stdio.h>
struct word { unsigned long bits[1]; };
__attribute__((noinline)) void mutate(struct word *v) { v->bits[0]=v->bits[0]*37+0x132; }
extern unsigned long generic(unsigned long,struct word,unsigned long *,struct word);
extern unsigned long __ebpfos_native_abi_generic(unsigned long,unsigned long,unsigned long *,unsigned long);
int main(void) {
 uint64_t state=0x591e315792;
 for(unsigned i=0;i<16384;i++) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  struct word a={{state}},b={{~state}},c=a,d=b;
  unsigned long ax=state>>7,bx=ax;unsigned which=i%3;
  unsigned long *ap=which==0?&a.bits[0]:which==1?&b.bits[0]:&ax;
  unsigned long *bp=which==0?&c.bits[0]:which==1?&d.bits[0]:&bx;
  unsigned long x=generic(state^17,a,ap,b);
  if(x!=__ebpfos_native_abi_generic(state^17,c.bits[0],bp,d.bits[0]) || ax!=bx || a.bits[0]!=c.bits[0] || b.bits[0]!=d.bits[0])return 1;
 }
 puts("public record formals: 16384 return/store pairs, 0 differences");return 0;
}
''')
run('clang-18','-O2','-static',out/'driver.c',out/'native.o','-o',out/'family')
(out/'controls.json').write_text(json.dumps(controls,indent=2))
print(json.dumps(dict(controls=len(controls),exports=3,refusals=len(controls)-3,pairs_per_execution=16384)))
