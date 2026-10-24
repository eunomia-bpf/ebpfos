#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Configured data declarations: allocation controls and one linkage family."""
import json
from pathlib import Path
import resource
import subprocess
import sys

resource.setrlimit(resource.RLIMIT_CORE, (0,0))
tool, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
pahole=Path(sys.argv[3]).resolve()
out.mkdir(parents=True,exist_ok=True)
def run(*args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    with (out/'commands.jsonl').open('a') as f:
        f.write(json.dumps(dict(argv=list(map(str,args)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
    p.check_returncode();return p.stdout

header='typedef unsigned long word; struct cell {word value;};\n'
actual=header+'''
word scalar=7; struct cell cells[16]={{9}};
word weak __attribute__((weak))=3;
const word readonly=4;
word init __attribute__((section(".init.data")))=5;
word pcpu __attribute__((section(".data..percpu")))=6;
void *pointer=&scalar;
unsigned short short_object=1;
'''
(out/'actual.c').write_text(actual)
run('clang-18','-O1','-fno-pie','-c',out/'actual.c','-o',out/'actual.o')
(out/'seed.c').write_text('int main(void){return 0;}\n')
run('clang-18','-g','-fno-pie','-c',out/'seed.c','-o',out/'seed.o')
run('clang-18','-no-pie','-Wl,--unique=.data..percpu',out/'actual.o',out/'seed.o','-o',out/'image')
capture=header+'''
extern word scalar,weak,init,pcpu,missing,short_object;
extern const word readonly;
extern void *pointer;
extern struct cell cells[];
'''
for name in ['scalar','cells','weak','readonly','init','pcpu','missing','pointer','short_object']:
    capture+='__attribute__((used)) __typeof__('+name+') *__ebpfos_data_type_'+name+'=&'+name+';\n'
(out/'capture.c').write_text(capture)
run('clang-18','-O1','-g','-emit-llvm','-c',out/'capture.c','-o',out/'capture.bc')
rows=json.loads(run(tool,out/'capture.bc',out/'image',out/'descriptions.bc'))
assert {x['symbol'] for x in rows if x['status']=='described'}=={'scalar','cells'},rows
assert next(x for x in rows if x['symbol']=='cells')['completed_array']
run('llc-18','-filetype=obj',out/'descriptions.bc','-o',out/'descriptions.o')
# COMMON metadata must leave the original strong allocations and their contents.
run('ld.lld-18','-r',out/'actual.o',out/'descriptions.o','-o',out/'augmented.o')
old=run('llvm-objcopy-18','--dump-section=.data='+str(out/'old.data'),out/'actual.o')
run('llvm-objcopy-18','--dump-section=.data='+str(out/'new.data'),out/'augmented.o')
assert (out/'old.data').read_bytes()==(out/'new.data').read_bytes()
run('clang-18','-no-pie','-Wl,--unique=.data..percpu',out/'actual.o',out/'descriptions.o',out/'seed.o','-o',out/'described-image')
run(pahole,'-J','--btf_features=var,global_var',out/'described-image')
reader=header+'''
extern word scalar; extern struct cell cells[];
word observe(word *output,word x) {
 word a=scalar,b=cells[3].value;*output+=a;return (a*37+b*113)^*output^x;
}
word *identity(void){return &scalar;}
'''
(out/'reader.c').write_text(reader)
run('clang-18','-O1','-g','-emit-llvm','-c',out/'reader.c','-o',out/'reader.bc')
assert run(tool,'attach',out/'reader.bc',out/'described-image',out/'described-reader.bc').strip()=='2'
run('llvm-diff-18',out/'reader.bc',out/'described-reader.bc','observe','identity')
run('llvm-dis-18',out/'described-reader.bc','-o',out/'described-reader.ll')
text=(out/'described-reader.ll').read_text()
assert 'global [16 x %struct.cell]' in next(x for x in text.splitlines() if x.startswith('@cells ='))
assert 'section ".ksyms"' not in text and '@scalar = external global i64' in text
# No second attachment: real C declarations are not replaced by shape matching.
assert run(tool,'attach',out/'described-reader.bc',out/'described-image',out/'twice.bc').strip()=='0'
controls=[dict(control=x['symbol'],status=x['status']) for x in rows]
controls.append(dict(control='metadata-only-body-and-array-completion',status='PASS'))
controls.append(dict(control='idempotent-real-declaration',status='PASS'))
for label,decl in [('pointer','extern void *scalar;'),('wrong_width','extern unsigned scalar;'),
                   ('definition','word scalar=0;'),('thread_local','_Thread_local word scalar;')]:
    source=header+decl+'\nword read(void){return (word)scalar;}\n'
    (out/(label+'.c')).write_text(source)
    run('clang-18','-g','-O1','-emit-llvm','-c',out/(label+'.c'),'-o',out/(label+'.bc'))
    assert run(tool,'attach',out/(label+'.bc'),out/'described-image',out/(label+'-out.bc')).strip()=='0'
    controls.append(dict(control=label,status='refused'))
# Exercise the observed line-zero LLVM-storage fallback separately from real C.
run('llvm-dis-18',out/'reader.bc','-o',out/'reader.ll')
s=(out/'reader.ll').read_text();cu=__import__('re').search(r'!llvm.dbg.cu = !\{!(\d+)\}',s).group(1)
extra='''
!90001 = !DIGlobalVariableExpression(var: !90002, expr: !DIExpression())
!90002 = distinct !DIGlobalVariable(name: "scalar", linkageName: "scalar", scope: !CU, file: !90003, type: !90004, isLocal: false, isDefinition: true)
!90003 = !DIFile(filename: "physical-layout-only", directory: "/")
!90004 = !DIBasicType(name: "__ebpfos_llvm_scalar_i64", size: 64, encoding: DW_ATE_unsigned)
'''.replace('!CU','!'+cu)
s=s.replace('@scalar = external global i64, align 8','@scalar = external global i64, align 8, !dbg !90001')+extra
(out/'physical.ll').write_text(s);run('llvm-as-18',out/'physical.ll','-o',out/'physical.bc')
assert run(tool,'attach',out/'physical.bc',out/'described-image',out/'physical-out.bc').strip()=='2'
run('llvm-diff-18',out/'physical.bc',out/'physical-out.bc','observe','identity')
controls.append(dict(control='line-zero-physical-fallback',status='PASS'))
for label, change, suffix in [
    ('annotated-fallback',lambda s:s.replace('isDefinition: true)\n!90003', 'isDefinition: true, annotations: !90005)\n!90003'),
     '\n!90005 = !{!90006}\n!90006 = !{!"btf_decl_tag", !"source-contract"}\n'),
    ('pointer-fallback',lambda s:s.replace('type: !90004, isLocal: false','type: !90005, isLocal: false'),
     '\n!90005 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !90004, size: 64)\n')]:
    (out/(label+'.ll')).write_text(change(s)+suffix)
    run('llvm-as-18',out/(label+'.ll'),'-o',out/(label+'.bc'))
    # The unrelated incomplete cells declaration may still be completed.
    assert run(tool,'attach',out/(label+'.bc'),out/'described-image',out/(label+'-out.bc')).strip()=='1'
    controls.append(dict(control=label,status='refused'))
    if label=='annotated-fallback':
        retained=(change(s)+suffix).replace('!dbg !90001','!ebpfos.source.global.debug !90007')+'\n!90007 = !{!90001}\n'
        (out/'retained-annotation.ll').write_text(retained)
        run('llvm-as-18',out/'retained-annotation.ll','-o',out/'retained-annotation.bc')
        assert run(tool,'attach',out/'retained-annotation.bc',out/'described-image',out/'retained-annotation-out.bc').strip()=='1'
        controls.append(dict(control='retained-source-annotation',status='refused'))
# The generic execution family compares both code paths against the same strong
# original scalar/array allocations, with aliased and disjoint destinations.
for stem in ['reader','described-reader']:
    run('llc-18','-filetype=obj',out/(stem+'.bc'),'-o',out/(stem+'.o'))
run('llvm-objcopy-18','--redefine-sym=observe=observe_after','--redefine-sym=identity=identity_after',out/'described-reader.o')
(out/'driver.c').write_text(header+r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern word scalar;extern struct cell cells[16];
extern word observe(word *,word),observe_after(word *,word);
extern word *identity(void),*identity_after(void);
int main(void) {
 if(identity()!=&scalar || identity_after()!=&scalar)return 1;
 uint64_t state=0x591e315792;
 for(unsigned i=0;i<8192;i++) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  struct cell seed[16],a[16];for(unsigned j=0;j<16;j++)seed[j].value=state*(j+1);
  scalar=state;memcpy(cells,seed,sizeof(seed));word x=state>>3;
  word first=observe(i&1?&scalar:&x,~state),saved=scalar,saved_x=x;memcpy(a,cells,sizeof(a));
  scalar=state;memcpy(cells,seed,sizeof(seed));x=state>>3;
  if(first!=observe_after(i&1?&scalar:&x,~state) || scalar!=saved || x!=saved_x || memcmp(a,cells,sizeof(a)))return 2;
 }
 puts("native data descriptions: 8192 result/full-store pairs, 0 differences");return 0;
}
''')
# The real strong definitions win; the description object adds no live cells.
run('clang-18','-O2','-static',out/'driver.c',out/'actual.o',out/'reader.o',out/'described-reader.o',out/'descriptions.o','-o',out/'family')
(out/'controls.json').write_text(json.dumps(controls,indent=2))
# Const externs may have no source debug description, especially incomplete
# C arrays. Complete them from a persistent, scalar-only native declaration;
# never turn a mutable native cell into a const promise.
constant_image='''typedef unsigned long word;
const unsigned char bytes[16]={1,3,5,7,9,11,13,15,17,19,21,23,25,27,29,31};
const word words[4]={11,22,33,44};
unsigned char mutable_bytes[16];
const unsigned char expired[16] __attribute__((section(".init.data")))={1};
const unsigned char cpu_bytes[16] __attribute__((section(".data..percpu")))={2};
const word *pointers[4]={words};
int main(void){return 0;}
'''
(out/'constant-image.c').write_text(constant_image)
run('clang-18','-O0','-g','-fno-pie','-no-pie','-Wl,--unique=.init.data',
    '-Wl,--unique=.data..percpu',out/'constant-image.c','-o',out/'constant-image')
run(pahole,'-J','--btf_features=var,global_var',out/'constant-image')
constant_reader='''typedef unsigned long word;
extern const unsigned char bytes[]; extern const word words[];
word observe(word x){return bytes[x&15]+words[x&3];}
'''
(out/'constant-reader.c').write_text(constant_reader)
run('clang-18','-O1','-g','-emit-llvm','-c',out/'constant-reader.c','-o',out/'constant-reader.bc')
assert run(tool,'attach',out/'constant-reader.bc',out/'constant-image',out/'constant-reader-out.bc').strip()=='2'
constant_ir=run('llvm-dis-18',out/'constant-reader-out.bc','-o','-')
for symbol,shape in [('bytes','[16 x i8]'),('words','[4 x i64]')]:
    declaration=next(line for line in constant_ir.splitlines()if line.startswith('@'+symbol+' ='))
    assert 'external' in declaration and 'constant '+shape in declaration,declaration
run('llvm-diff-18',out/'constant-reader.bc',out/'constant-reader-out.bc','observe')
assert run(tool,'attach',out/'constant-reader-out.bc',out/'constant-image',out/'constant-twice.bc').strip()=='0'
controls.extend([dict(control='constant-array-element-qualifiers-and-extents',status='PASS'),
                 dict(control='constant-declaration-idempotence',status='PASS')])
for label,declaration,expression in [
    ('const-from-mutable','extern const unsigned char mutable_bytes[];','mutable_bytes[x&15]'),
    ('const-wrong-width','extern const unsigned short bytes[];','bytes[x&15]'),
    ('const-wrong-count','extern const unsigned char bytes[8];','bytes[x&7]'),
    ('const-expired','extern const unsigned char expired[];','expired[x&15]'),
    ('const-percpu','extern const unsigned char cpu_bytes[];','cpu_bytes[x&15]'),
    ('const-pointer-elements','extern const word *const pointers[];','(word)pointers[x&3]'),
    ('const-definition','const unsigned char bytes[16]={9};','bytes[x&15]')]:
    (out/(label+'.c')).write_text('typedef unsigned long word;\n'+declaration+
        '\nword observe(word x){return '+expression+';}\n')
    run('clang-18','-O1','-g','-emit-llvm','-c',out/(label+'.c'),'-o',out/(label+'.bc'))
    assert run(tool,'attach',out/(label+'.bc'),out/'constant-image',out/(label+'-out.bc')).strip()=='0',label
    controls.append(dict(control=label,status='refused'))
(out/'controls.json').write_text(json.dumps(controls,indent=2))
print(json.dumps(dict(controls=len(controls),described=2,constant_described=2,pairs_per_execution=8192)))
