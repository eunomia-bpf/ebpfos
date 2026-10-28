"""Late exits retain all source work and only relax noreturn optimization facts."""

from pathlib import Path

import argparse,re,subprocess,os

source=r'''
target triple="bpf"
declare void @native_exit(i64) #0
declare void @unrelated_stop() #0
declare void @terminal() #0
declare void @terminal_without_attribute()
declare void @llvm.trap() #0
define void @void_stop(i64 %x) #0 {
 call void @native_exit(i64 %x) #0
 unreachable
}
define i32 @int_stop(i64 %x) #0 {
 call void @void_stop(i64 %x) #0
 unreachable
}
define i64 @indirect_stop(ptr %f,i64 %x) #0 {
 call void %f(i64 %x) #0
 unreachable
}
define i16 @asm_stop() #0 {
 call void asm sideeffect "", "~{memory}"() #0
 unreachable
}
define i8 @undefined_scalar(){unreachable}
define void @trap_stop() #0 {call void @llvm.trap()
 unreachable}
define i32 @ordinary(ptr %p,i32 %x) #1 {
 store volatile i32 %x,ptr %p
 %v=load volatile i32,ptr %p
 ret i32 %v
}
define i64 @loop(i64 %x) {
 br label %again
again:
 %v=phi i64 [%x,%0],[%n,%again]
 %n=add i64 %v,1
 br label %again
}
define ptr @pointer_stop() #0 {call void @native_exit(i64 1)
 unreachable}
define double @float_stop() #0 {call void @native_exit(i64 1)
 unreachable}
define {i64,i64} @aggregate_stop() #0 {call void @native_exit(i64 1)
 unreachable}
define i128 @wide_stop() #0 {call void @native_exit(i64 1)
 unreachable}
define void @unknown_external() #0 {call void @unrelated_stop()
 unreachable}
define void @terminal_forwarder() #0 {call void @terminal()
 unreachable}
define i32 @terminal_caller() #0 {call void @terminal_forwarder()
 unreachable}
define void @operation_stop() #0 {call void asm sideeffect "", "~{memory}"() #2
 unreachable}
define void @registered_terminal(){call void @terminal_without_attribute()
 unreachable}
attributes #0={noreturn nounwind convergent}
attributes #1={noinline nounwind}
attributes #2={"ebpfos.koperation.func"="123"}
'''

def run(label,argv,native=True):
 env={k:v for k,v in os.environ.items()if k!='EBPFOS_NATIVE_SET'}
 if native:env['EBPFOS_NATIVE_SET']=str(out/'native.def')
 r=subprocess.run(list(map(str,argv)),capture_output=True,text=True,env=env);(out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout


def main():
    global a, after, attrs, before, body, count, flags, group, i, k, l, line, name, normalize, out, p, ret, text, v, work
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lower',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    (out/'before.ll').write_text(source)
    (out/'native.def').write_text('NATIVE_FUNCTION(native_exit,native_exit,KF_DESTRUCTIVE)\nNATIVE_FUNCTION(terminal,terminal,KF_NORETURN | KF_DESTRUCTIVE)\nNATIVE_FUNCTION(terminal_without_attribute,terminal_without_attribute,KF_NORETURN)\n')
    assert run('lower',[a.lower.resolve(),out/'before.ll',out/'after.bc']).strip()=='UNREACHABLE_EXITS 3'
    after=run('after-ir',['llvm-dis-18',out/'after.bc','-o','-'])
    (out/'after.ll').write_text(after)
    before=run('before-ir',['opt-18','-passes=verify','-S',out/'before.ll','-o','-'])
    body=lambda t,n:re.search(r'^define[^\n]*@'+n+r'\(.*?^}',t,re.M|re.S)[0]
    for name,ret in [('void_stop','ret void'),('int_stop','ret i32 0'),('undefined_scalar','ret i8 0')]:
     assert ret in body(after,name) and 'unreachable'not in body(after,name),name
    for name in ['pointer_stop','float_stop','aggregate_stop','wide_stop','indirect_stop','asm_stop','trap_stop','unknown_external','terminal_forwarder','terminal_caller','operation_stop','registered_terminal']:
     assert 'unreachable'in body(after,name),name
    for name in ['ordinary','loop']:
     normalize=lambda x:re.sub(r'#\d+','!attrs',body(x,name))
     assert normalize(before)==normalize(after),name
    work=lambda t:[re.sub(r'#\d+','!attrs',l.strip())for l in t.splitlines()if re.search(r'\b(call|load|store)\b',l)and not l.startswith(';')]
    assert work(before)==work(after)
    attrs={k:v for k,v in re.findall(r'^attributes #(\d+) = \{([^}]+)\}',after,re.M)}
    for name in ['void_stop','int_stop']:
     line=body(after,name).splitlines()[0];group=re.search(r'#(\d+)',line)
     assert group and 'noreturn'not in attrs[group[1]] and 'nounwind'in attrs[group[1]] and 'convergent'in attrs[group[1]],name
    for name in ['unrelated_stop','terminal','llvm.trap']:
     line=next(l for l in after.splitlines()if l.startswith('declare')and'@'+name+'('in l);assert 'noreturn'in attrs[re.search(r'#(\d+)',line)[1]]
    assert run('repeat',[a.lower.resolve(),out/'after.bc',out/'repeat.bc']).strip()=='UNREACHABLE_EXITS 0'
    for i,(flags,count)in enumerate([('0',3),('KF_DESTRUCTIVE | KF_RET_NULL',3),('KF_NORETURN',1),('131072',1),('0x20000 | 64',1),('UNKNOWN_FLAGS',1),(None,1)]):
     text='NATIVE_FUNCTION(terminal,terminal,KF_NORETURN)\n'
     if flags is not None:text+='NATIVE_FUNCTION(native_exit,native_exit,'+flags+')\n'
     (out/'native.def').write_text(text)
     assert run('flags-'+str(i),[a.lower.resolve(),out/'before.ll',out/('flags-'+str(i)+'.bc')]).strip()=='UNREACHABLE_EXITS '+str(count)
    assert run('no-registry',[a.lower.resolve(),out/'before.ll',out/'no-registry.bc'],False).strip()=='UNREACHABLE_EXITS 1'
    print('UNREACHABLE_EXITS function_cases=17 registry_cases=8 source_operations_preserved=1 loops_unchanged=1 second_pass=0 registered_terminals_preserved=1')
