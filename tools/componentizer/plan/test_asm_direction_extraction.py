#!/usr/bin/env python3
"""A decoded native DF summary survives extraction without its hidden callee."""
import argparse
import gzip
import json
import os
import re
from pathlib import Path
import subprocess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('plugin','units','probe','out'):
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
''')
    run('leaf',['clang-18','-target','x86_64-linux-gnu','-O2','-c',out/'leaf.c','-o',out/'leaf.o'])
    run('wrapper',['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',out/'wrapper.S','-o',out/'wrapper.o'])
    run('image',['ld.lld-18','-e','df_wrapper','--Map='+str(out/'image.map'),out/'wrapper.o',out/'leaf.o','-o',out/'image.elf'])
    catalog=dict(linker_map=str(out/'image.map'),functions=[dict(function='df_wrapper',size=1,
        source_candidates=[dict(object=str(out/'wrapper.o'),nonrelocated_bytes_match=True)])])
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
    run('producer',['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-asm-file-batch,verify','-S',out/'source.ll','-o',out/'lifted.ll'],env)
    lifted=(out/'lifted.ll').read_text()
    assert 'ebpfos.asm.df-preserves-if-clear' in lifted,lifted
    run('extract',[''+str(args.units.resolve()),'--input',out/'lifted.ll',
        '--out',out/'units','--select-function=root'])
    unit=next((out/'units').glob('[0-9]*.bc'))
    ir=run('unit',['llvm-dis-18',unit,'-o','-'])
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
        result=json.loads(run(name,[args.probe.resolve(),path]))
        expected=name=='retained'
        assert result[-1]['function']=='root' and result[-1]['clear']==expected,(name,result)
        rows.append(dict(control=name,clear=result[-1]['clear'],expected=expected))
    (out/'rows.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS decoded summary producer, extraction and three DF controls; host only')


if __name__=='__main__':
    main()
