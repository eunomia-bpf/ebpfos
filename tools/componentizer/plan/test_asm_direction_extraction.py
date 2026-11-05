#!/usr/bin/env python3
"""A decoded native DF summary survives extraction without its hidden callee."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
import argparse
import gzip
import json
import os
import re
from pathlib import Path
import subprocess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('plugin','assembly-plugin','units','probe','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    commands=[]
    def run(label,argv,env=None):
        argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True,env=env)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
        commands.append(dict(label=label,argv=argv,rc=result.returncode))
        (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        assert result.returncode==0,(label,result.stderr.decode(errors='replace'))
        return result.stdout.decode()
    run = partial(run_logged, commands=commands, newline='\n', log_first=True, check=__debug__, failure=lambda result, label, expected: AssertionError((label, result.stderr.decode(errors='replace'))))
    (out/'leaf.c').write_text('unsigned long hidden_effect(unsigned long x) { return x+7; }\n')
    (out/'wrapper.S').write_text('''.text
.globl df_wrapper
.type df_wrapper,@function
df_wrapper:
 pushq %rbx
 call hidden_effect
 popq %rbx
 retq
.size df_wrapper,.-df_wrapper
.globl protected_leaf
.type protected_leaf,@function
protected_leaf:
 leaq 7(%rcx),%rcx
 retq
.size protected_leaf,.-protected_leaf
''')
    run(['clang-18', '-target', 'x86_64-linux-gnu', '-O2', '-c', out / 'leaf.c', '-o', out / 'leaf.o'], out / ('leaf' + '.log.gz'), record=out / 'commands.json', label='leaf', env=None).stdout.decode()
    run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj', out / 'wrapper.S', '-o', out / 'wrapper.o'], out / ('wrapper' + '.log.gz'), record=out / 'commands.json', label='wrapper', env=None).stdout.decode()
    run(['ld.lld-18', '-e', 'df_wrapper', '--Map=' + str(out / 'image.map'), out / 'wrapper.o', out / 'leaf.o', '-o', out / 'image.elf'], out / ('image' + '.log.gz'), record=out / 'commands.json', label='image', env=None).stdout.decode()
    catalog=dict(linker_map=str(out/'image.map'),functions=[dict(function='df_wrapper',size=1,
        source_candidates=[dict(object=str(out/'wrapper.o'),nonrelocated_bytes_match=True)]),
        dict(function='protected_leaf',size=1,source_candidates=[dict(
            object=str(out/'wrapper.o'),nonrelocated_bytes_match=True)])])
    (out/'catalog.json').write_text(json.dumps(catalog));(out/'features.tsv').write_text('7 0\n')
    source='''target triple = "x86_64-pc-linux-gnu"
declare i64 @hidden_effect(i64)
define i64 @root(i64 %seed) {
 %x = call i64 asm sideeffect "call df_wrapper", "={ax},{di},~{flags},~{dirflag}"(i64 %seed)
 %y = call i64 asm sideeffect "addq $$1,$0", "=r,0,~{flags},~{dirflag}"(i64 %x)
 ret i64 %y
}
'''
    (out/'source.ll').write_text(source)
    env=dict(os.environ,EBPFOS_ASM_FILES_CATALOG=str(out/'catalog.json'),
        EBPFOS_ASM_FILES_IMAGE=str(out/'image.elf'),EBPFOS_ASM_FILES_FEATURES=str(out/'features.tsv'),
        EBPFOS_ASM_FILES_REPORT=str(out/'report.json'))
    run(['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()), '-passes=ebpfos-asm-file-batch,verify', '-S', out / 'source.ll', '-o', out / 'lifted.ll'], out / ('producer' + '.log.gz'), record=out / 'commands.json', label='producer', env=env).stdout.decode()
    lifted=(out/'lifted.ll').read_text()
    assert 'ebpfos.asm.df-preserves-if-clear' in lifted,lifted
    run(['' + str(args.units.resolve()), '--input', out / 'lifted.ll', '--out', out / 'units', '--select-function=root'], out / ('extract' + '.log.gz'), record=out / 'commands.json', label='extract', env=None).stdout.decode()
    unit=next((out/'units').glob('[0-9]*.bc'))
    ir=run(['llvm-dis-18', unit, '-o', '-'], out / ('unit' + '.log.gz'), record=out / 'commands.json', label='unit', env=None).stdout.decode()
    assert '@hidden_effect' not in ir,ir
    assert 'ebpfos.asm.df-preserves-if-clear' in ir,ir
    rows=[]
    set_ir=re.sub(r'(^define [^\n]*@root[^\n]*\{\n)',
        r'\1  call void asm sideeffect "std", "~{dirflag}"()\n',ir,flags=re.M)
    cases={'retained':ir,'missing':ir.replace('ebpfos.asm.df-preserves-if-clear','unrelated.fact'),
        'set':set_ir}
    assert cases['set']!=ir
    for name,text in cases.items():
        path=out/(name+'.ll');path.write_text(text)
        result=json.loads(run([args.probe.resolve(), path], out / (name + '.log.gz'), record=out / 'commands.json', label=name, env=None).stdout.decode())
        expected=name=='retained'
        assert result[-1]['function']=='root' and result[-1]['clear']==expected,(name,result)
        rows.append(dict(control=name,clear=result[-1]['clear'],expected=expected))
    (out/'rows.json').write_text(json.dumps(rows,indent=2)+'\n')
    # The protected CALL's operand uses a projected register ABI. Its decoded
    # body must accompany the root even when the original native name exists.
    protected = '''target triple = "x86_64-pc-linux-gnu"
define i64 @protected_leaf(i64 %x) {
 %y = add i64 %x, 7
 ret i64 %y
}
define i64 @protected_root(i64 %seed) {
 %x = callbr i64 asm sideeffect "call $1", "={r0},i,{r1},!i"(ptr @protected_leaf, i64 %seed)
     to label %normal [label %fault], !ebpfos.asm.protected-call !0
normal:
 ret i64 %x
fault:
 ret i64 %seed
}
!0 = !{ptr @protected_leaf, i32 7}
'''
    (out/'native-symbols.txt').write_text('protected_leaf\nprotected_root\n')
    body_rows=[]
    for name,text,expected in (
            ('protected-body',protected,True),
            ('protected-declaration',protected.replace(
                'define i64 @protected_leaf(i64 %x) {\n %y = add i64 %x, 7\n ret i64 %y\n}',
                'declare i64 @protected_leaf(i64)'),False),
            ('mismatched-protected-id',protected.replace('i32 7}', 'i32 0}'),False),
            ('unannotated-function-operand',protected.replace(
                ', !ebpfos.asm.protected-call !0',''),False)):
        source=out/(name+'.ll');source.write_text(text)
        run([args.units.resolve(), '--input', source, '--out', out / name, '--native-symbols', out / 'native-symbols.txt', '--select-function=protected_root'], out / (name + '.log.gz'), record=out / 'commands.json', label=name, env=None).stdout.decode()
        unit=next((out/name).glob('[0-9]*.bc'))
        ir=run(['llvm-dis-18', unit, '-o', '-'], out / (name + '-unit' + '.log.gz'), record=out / 'commands.json', label=name + '-unit', env=None).stdout.decode()
        retained=bool(re.search(r'^define [^\n]*@protected_leaf\(',ir,re.M))
        assert retained==expected,(name,ir)
        assert re.search(r'^define [^\n]*@protected_root\(',ir,re.M),ir
        body_rows.append(dict(control=name,body_retained=retained,expected=expected))
    # Exercise the real MC producer without any KOperation binding table.
    (out/'protected-source.ll').write_text('''target triple = "x86_64-pc-linux-gnu"
define i64 @protected_source(i64 %seed) {
 %x = call i64 asm sideeffect "1: call protected_leaf\\0A2:\\0A.pushsection __ex_table,\\22a\\22\\0A.balign 4\\0A.long 1b-.\\0A.long 2b-.\\0A.long 3\\0A.popsection", "={cx},0,~{flags},~{dirflag}"(i64 %seed)
 ret i64 %x
}
''')
    run(['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()), '-passes=ebpfos-asm-file-batch,verify', '-S', out / 'protected-source.ll', '-o', out / 'protected-lifted.ll'], out / ('protected-producer' + '.log.gz'), record=out / 'commands.json', label='protected-producer', env=env).stdout.decode()
    lifted=(out/'protected-lifted.ll').read_text()
    assert 'ebpfos.asm.protected-call' in lifted,lifted
    assert '(3 << 32)' in lifted,lifted
    assert '.8byte 5 | (1 << 16)' not in lifted,lifted
    assert 'ebpfos.koperation.bindings' not in lifted,lifted
    run([args.units.resolve(), '--input', out / 'protected-lifted.ll', '--out', out / 'generated-unit', '--native-symbols', out / 'native-symbols.txt', '--select-function=protected_source'], out / ('generated-extract' + '.log.gz'), record=out / 'commands.json', label='generated-extract', env=None).stdout.decode()
    unit=next((out/'generated-unit').glob('[0-9]*.bc'))
    ir=run(['llvm-dis-18', unit, '-o', '-'], out / ('generated-unit' + '.log.gz'), record=out / 'commands.json', label='generated-unit', env=None).stdout.decode()
    assert re.search(r'^define [^\n]*@protected_leaf\(',ir,re.M),ir
    body_rows.append(dict(control='generated-without-descriptor',body_retained=True,expected=True))
    (out/'store-source.ll').write_text(r'''target triple = "x86_64-pc-linux-gnu"
define i32 @protected_store_source(ptr %destination, i64 %value) {
 %error = call i32 asm sideeffect "1:movq $2,($1)\0Axorl %eax,%eax\0Ajmp 2f\0A3:movl $$-14,%eax\0A2:\0A.pushsection __ex_table,\22a\22\0A.balign 4\0A.long 1b-.\0A.long 3b-.\0A.long 3\0A.popsection", "={ax},{cx},{dx},~{memory},~{flags},~{dirflag}"(ptr %destination, i64 %value)
 ret i32 %error
}
''')
    run(['opt-18', '-load-pass-plugin=' + str(args.assembly_plugin.resolve()), '-passes=p-x86-lower,verify', '-S', out / 'store-source.ll', '-o', out / 'store-lifted.ll'], out / ('store-producer' + '.log.gz'), record=out / 'commands.json', label='store-producer', env=env).stdout.decode()
    stores=(out/'store-lifted.ll').read_text()
    assert 'ebpfos.asm.protected-store' in stores,stores
    assert '"bpf.asm"' in stores,stores
    assert 'ebpfos.koperation.memory' in stores,stores
    assert 'fault_store' not in stores,stores
    assert '.8byte 5 | (1 << 16)' not in stores,stores
    body_rows.append(dict(control='ordinary-store-without-descriptor',body_retained=True,expected=True))
    (out/'rep-source.ll').write_text('target triple = "x86_64-pc-linux-gnu"\ndefine {i64,ptr,ptr} @protected_rep_source(ptr %destination,ptr %source,i64 %bytes) {\n %count=lshr i64 %bytes,3\n %result=call {i64,ptr,ptr} asm sideeffect "1:rep movsq\\0A2:\\0A.pushsection __ex_table,\\22a\\22\\0A.balign 4\\0A.long 1b-.\\0A.long 2b-.\\0A.long 3\\0A.popsection", "={cx},={di},={si},0,1,2,~{memory},~{dirflag}"(i64 %count,ptr %destination,ptr %source)\n ret {i64,ptr,ptr} %result\n}\n!ebpfos.koperation.bindings = !{!0}\n!0 = !{!"fault_rep_movsq",i32 123456}\n')
    run(['opt-18', '-load-pass-plugin=' + str(args.assembly_plugin.resolve()), '-passes=p-x86-lower,verify', '-S', out / 'rep-source.ll', '-o', out / 'rep-lifted.ll'], out / ('rep-producer' + '.log.gz'), record=out / 'commands.json', label='rep-producer', env=env).stdout.decode()
    rep=(out/'rep-lifted.ll').read_text()
    assert 'callbr i64 asm sideeffect' in rep,rep
    assert '={r4},{r1},{r2},0,!i' in rep,rep
    assert '.8byte 485' in rep and '"bpf.asm"' in rep,rep
    assert 'icmp ne i64' not in rep,rep
    body_rows.append(dict(control='fixed-register-rep-post-effect-edge',body_retained=True,expected=True))
    (out/'protected-body-rows.json').write_text(json.dumps(body_rows,indent=2)+'\n')
    print('PASS decoded DF summary and protected CALL extraction controls; host only')
