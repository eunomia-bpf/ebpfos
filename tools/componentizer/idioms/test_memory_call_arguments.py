#!/usr/bin/env python3
"""Memory-call ABI placement retains source effects, interfaces and open edges."""
import argparse,json,re,subprocess
from pathlib import Path


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--units',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--assembly-plugin',type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];verdicts={}
    def run(label,argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        r.check_returncode();return r.stdout
    signature='ptr %a,ptr %b,ptr %c,ptr %d,ptr %e,i64 %seed,i64 %flags'
    actual='ptr @a,ptr @b,ptr @c,ptr @d,ptr @e,i64 %seed,i64 7'
    for name in ('normal','weak','preemptable','escaped','optnone','binding','mixed-binding',
                 'musttail','large','large-shared','large-addressed','many-blocks','assembly','assembly-memory','assembly-unknown','four-capabilities','no-norecurse','open-leaf',
                 'self-recursive','mutual-recursive'):
        linkage='weak dso_local' if name=='weak' else '' if name=='preemptable' else 'dso_local'
        attrs='noinline' + ('' if name in ('no-norecurse','self-recursive','mutual-recursive') else ' norecurse') + (' optnone' if name=='optnone' else '')
        extra='@escape=global ptr @apply\n' if name in ('escaped','large-addressed') else 'declare i64 @open_leaf(i64)\n' if name=='open-leaf' else ''
        body='%v=load volatile i64,ptr %a\n'
        body+=''.join(f'%read{n}=load volatile i64,ptr %{n}\n' for n in 'bcd')
        body+=('%reade=ptrtoint ptr %e to i64\n' if name=='four-capabilities' else '%reade=load volatile i64,ptr %e\n')
        body+='%sum0=add i64 %v,%readb\n%sum1=add i64 %sum0,%readc\n%sum2=add i64 %sum1,%readd\n%sum3=add i64 %sum2,%reade\n%next=add i64 %sum3,%seed\nstore volatile i64 %next,ptr %a\n'
        if name.startswith('large'):body+=''.join(f'%extra{i}=load volatile i64,ptr %a\nstore volatile i64 %extra{i},ptr %b\n' for i in range(140))
        if name=='assembly':body+='call void asm sideeffect "nop", ""()\n'
        if name=='assembly-memory':body+='call void asm sideeffect "", "~{memory}"()\n'
        if name=='assembly-unknown':body+='call void asm sideeffect "unsupported_opcode", ""()\n'
        if name=='open-leaf':body+='%leaf=call i64 @open_leaf(i64 %seed)\n'
        if name in ('self-recursive','mutual-recursive'):
            target='apply' if name=='self-recursive' else 'other'
            body+=f'%recursive=call i64 @{target}({signature})\n'
        body+='ret i64 %next\n'
        if name=='many-blocks':
            body='br label %block0\n'+''.join(f'block{i}:\n%bit{i}=icmp eq i64 %flags,{i}\nbr i1 %bit{i},label %write{i},label %block{i+1}\nwrite{i}:\nstore volatile i64 %seed,ptr %a\nbr label %block{i+1}\n' for i in range(9))+'block9:\n'+body
        formals=signature.replace('ptr %e','ptr "ebpfos.address.value"="i64" %e') if name=='four-capabilities' else signature
        ir='target datalayout="e-m:e-p:64:64-i64:64-n32:64-S128"\n'
        ir+=''.join(f'@{n}=global i64 0,align 8\n' for n in 'abcde')+extra
        ir+=f'define {linkage} i64 @apply({formals}) {attrs} !ebpfos.source.write.fields !0 !ebpfos.source.write.ranges !1 !ebpfos.source.write.globals !2 !ebpfos.source.write.bitfields !3 {{\n{body}}}\n'
        if name=='mutual-recursive':
            ir+=f'define dso_local i64 @other({signature}) noinline {{\n{body.replace("@other(","@apply(")}}}\n'
        entry_formals=signature if name=='musttail' else 'i64 %seed'
        call_actual=signature if name=='musttail' else actual
        binding=', !ebpfos.binding !0' if name=='binding' else ''
        ir+=f'define dso_local i64 @entry({entry_formals}) {{\n%value={"musttail " if name=="musttail" else ""}call i64 @apply({call_actual}){binding}\nret i64 %value\n}}\n'
        if name=='large-shared':
            ir+=f'define dso_local i64 @second_entry(i64 %seed) {{\n%value=call i64 @apply({actual})\nret i64 %value\n}}\n'
        if name=='mixed-binding':
            ir+=f'define dso_local i64 @bound_entry(i64 %seed) {{\n%value=call i64 @apply({actual}), !ebpfos.binding !0\nret i64 %value\n}}\n'
        ir+='!0=!{}\n!1=!{!"source-ranges"}\n!2=!{!"source-globals"}\n!3=!{!"source-bitfields"}\n'
        source=a.out/(name+'.ll');source.write_text(ir)
        run(name+'-source-verify',['opt-18','-passes=verify',source,'-disable-output'])
        prepared=a.out/(name+'-prepared');run(name+'-prepare',[a.units.resolve(),'--prepare','--input',source,'--out',prepared])
        text=run(name+'-ir',['llvm-dis-18',prepared/'linked.bc','-o','-'])
        entry=re.search(r'(?ms)^define[^\n]*@entry\([^\n]*\n(.*?)^}',text)[1]
        wanted=name in ('normal','open-leaf','no-norecurse','escaped','mixed-binding','many-blocks','large',
                        'large-shared','large-addressed','assembly','assembly-memory','assembly-unknown')
        assert ('call i64 @apply(' not in entry)==wanted,(name,entry)
        assert re.search(r'^define[^\n]*@apply\(',text,re.M),name
        if name in ('escaped','large-addressed'):assert '@escape = global ptr @apply' in text
        if name=='mixed-binding':
            blocked=re.search(r'(?ms)^define[^\n]*@bound_entry\([^\n]*\n(.*?)^}',text)[1]
            assert 'call i64 @apply(' in blocked and '!ebpfos.binding' in blocked
        if wanted:
            assert 'load volatile i64' in entry and 'store volatile i64' in entry
            assert '!ebpfos.source.write.function' in entry
            assert all(x in text for x in ('source-ranges','source-globals','source-bitfields'))
        if name.startswith('large'):
            assert entry.count('load volatile i64')==145
            assert entry.count('store volatile i64')==141
        if name=='large-shared':
            second=re.search(r'(?ms)^define[^\n]*@second_entry\([^\n]*\n(.*?)^}',text)[1]
            assert 'call i64 @apply(' not in second
            assert second.count('load volatile i64')==145
            assert second.count('store volatile i64')==141
        if name=='open-leaf':assert 'call i64 @open_leaf' in entry
        if name.startswith('assembly'):
            spelling={'assembly':'nop','assembly-memory':'','assembly-unknown':'unsupported_opcode'}[name]
            assert 'asm sideeffect "'+spelling+'"' in entry
            if name=='assembly-memory':assert '"~{memory}"' in entry
            if name=='assembly-unknown' and a.assembly_plugin:
                argv=['opt-18','-load-pass-plugin='+str(a.assembly_plugin.resolve()),
                      '-passes=p-x86-require-lowered,verify',str(prepared/'linked.bc'),'-disable-output']
                result=subprocess.run(argv,capture_output=True,text=True)
                (a.out/'unknown-assembly-check.log').write_text(result.stdout+result.stderr)
                commands.append(dict(label='unknown-assembly-check',argv=argv,rc=result.returncode))
                (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
                assert result.returncode and 'caller template did not assemble in entry' in result.stderr
        if name=='normal':
            again=a.out/'repeat-prepared';run('repeat-prepare',[a.units.resolve(),'--prepare','--input',prepared/'linked.bc','--out',again])
            repeated=run('repeat-ir',['llvm-dis-18',again/'linked.bc','-o','-'])
            assert text.splitlines()[1:]==repeated.splitlines()[1:]
        verdicts[name]=dict(inlined=wanted,original_interface_retained=True)
    fixture=Path(__file__).parent/'fixtures/memory_call_arguments.c';source=a.out/'control.bc'
    run('control-source',['clang-18','-O2','-g','-emit-llvm','-c',fixture,'-o',source])
    prepared=a.out/'control-prepared';run('control-prepare',[a.units.resolve(),'--prepare','--input',source,'--out',prepared])
    run('control-verify',['opt-18','-passes=verify',prepared/'linked.bc','-disable-output'])
    text=run('control-ir',['llvm-dis-18',prepared/'linked.bc','-o','-'])
    assert re.search(r'^define[^\n]*@memory_apply\(.*ptr .*ptr .*ptr .*ptr .*ptr .*i64 .*i64 ',text,re.M)
    entry=re.search(r'(?ms)^define[^\n]*@memory_step\([^\n]*\n(.*?)^}',text)[1]
    assert '@memory_apply(' not in entry and entry.count('store volatile i64')>=5
    shared=a.out/'shared-control.bc'
    run('shared-control-source',['clang-18','-O2','-g','-DLARGE_SHARED_MEMORY_CONTROL',
        '-emit-llvm','-c',fixture,'-o',shared])
    shared_prepared=a.out/'shared-control-prepared'
    run('shared-control-prepare',[a.units.resolve(),'--prepare','--input',shared,'--out',shared_prepared])
    text=run('shared-control-ir',['llvm-dis-18',shared_prepared/'linked.bc','-o','-'])
    assert re.search(r'^define[^\n]*@memory_apply\(',text,re.M)
    for name in ('memory_step','memory_second_step'):
        body=re.search(r'(?ms)^define[^\n]*@'+name+r'\([^\n]*\n(.*?)^}',text)[1]
        assert '@memory_apply(' not in body
        assert body.count('store volatile i64')==48
    variadic=a.out/'variadic-control.bc'
    run('variadic-control-source',['clang-18','-O2','-g','-DVARIADIC_MEMORY_CONTROL',
        '-emit-llvm','-c',fixture,'-o',variadic])
    variadic_prepared=a.out/'variadic-control-prepared'
    run('variadic-control-prepare',[a.units.resolve(),'--prepare','--input',variadic,'--out',variadic_prepared])
    run('variadic-control-verify',['opt-18','-passes=verify',variadic_prepared/'linked.bc','-disable-output'])
    text=run('variadic-control-ir',['llvm-dis-18',variadic_prepared/'linked.bc','-o','-'])
    body=re.search(r'(?ms)^define[^\n]*@memory_step\([^\n]*\n(.*?)^}',text)[1]
    assert '@memory_apply(' not in body and body.count('store volatile i64')==6
    assert 'call void @llvm.va_start' not in text
    assert 'sysv-x86_64-gp6-overflow8' in text
    result=dict(cases=verdicts,source_effects_and_write_declarations_retained=True,
                open_dependency_retained=True,idempotent=True,generic_body_inlined=True,
                shared_large_generic_body_inlined=True,
                stock_admission_claim=False)
    (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
