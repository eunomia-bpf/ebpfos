"""Scoped MC IRQ KOperation controls; execution belongs to one KVM family."""

import argparse,gzip,json,subprocess

from pathlib import Path

source=r'''target triple="x86_64-pc-linux-gnu"
declare void @conditional_effect()
define i64 @region(i64 %data) {
entry:
 %flags=call i64 asm sideeffect "pushfq; popq $0", "=r,~{memory},~{dirflag},~{fpsr},~{flags}"()
 call void asm sideeffect "cli", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 %value=xor i64 %data,42
 %masked=and i64 %flags,512
 %off=icmp eq i64 %masked,0
 br i1 %off,label %done,label %enable
enable:
 EFFECT
 call void asm sideeffect "sti", "~{memory},~{dirflag},~{fpsr},~{flags}"()
 br label %done
done:
 ret i64 %value
}
!ebpfos.koperation.bindings=!{!0,!1,!2}
!0=!{!"cli_save",i32 101}
!1=!{!"irq_restore_if",i32 RESTORE}
!2=!{!"pushf64",i32 103}
'''

rows=[]


def main():
    global a, cmd, effect, escaped, f, inp, name, out, p, r, restore, result, success, text
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for name,effect,restore,escaped,success in [('fold','',102,False,True),('effectful','call void @conditional_effect()',102,False,True),('absent_restore','',0,False,False),('escaped_flags','',102,True,False)]:
     text=source.replace('EFFECT',effect).replace('RESTORE',str(restore))
     if escaped:text=text.replace('ret i64 %value','ret i64 %flags')
     inp=a.out/(name+'.ll');out=a.out/(name+'.out.ll');inp.write_text(text)
     cmd=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=p-x86-lower,verify','-S',str(inp),'-o',str(out)]
     r=subprocess.run(cmd,capture_output=True)
     with gzip.open(a.out/(name+'.log.gz'),'wb') as f:f.write(r.stdout+r.stderr)
     assert r.returncode==0,(name,r.stderr.decode())
     result=out.read_text()
     if name=='absent_restore':
      assert 'call void @bpf_local_irq_save' in result and 'call void @bpf_local_irq_restore' in result
     else:
      assert ('"cli"' not in result)==success,(name,result)
      assert 'bpf_local_irq_save' not in result and 'bpf_local_irq_restore' not in result
     if success:
      assert '!ebpfos.koperation.memory' in result
      assert 'popfq' not in result
      if effect:assert 'call void @conditional_effect()' in result
     rows.append(dict(control=name,lowered=success,argv=cmd))
    with gzip.open(a.out/'controls.json.gz','wt') as f:json.dump(rows,f,indent=2)
    print('4 IRQ binding controls passed; placeholder IDs never loaded.')
