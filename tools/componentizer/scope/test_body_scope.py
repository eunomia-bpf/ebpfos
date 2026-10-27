#!/usr/bin/env python3
"""Exercise closed scalar/stack scope facts using real LLVM inputs."""
import argparse,gzip,hashlib,json,subprocess,tempfile
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    args=parser.parse_args();tool=args.tool.resolve()
    with tempfile.TemporaryDirectory(prefix='scope-body-',dir='/var/tmp/ebpfos-p') as directory:
        work=Path(directory);source=work/'bodies.ll'
        source.write_text('''
@outside = global i64 0
@closed_alias = alias i64 (i64), ptr @leaf
@weak_alias = weak alias i64 (i64), ptr @leaf
declare i64 @native(i64) nounwind willreturn memory(none)
declare ptr @llvm.thread.pointer() nounwind willreturn memory(none)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) nounwind

define i64 @leaf(i64 %x) { %v = add i64 %x, 1
  ret i64 %v }
define i64 @private_stack(i64 %x) { %a = alloca [2 x i64]
  %p = getelementptr [2 x i64], ptr %a, i32 0, i32 1
  call void @llvm.lifetime.start.p0(i64 16, ptr %a)
  store volatile i64 %x, ptr %p
  %v = load volatile i64, ptr %p
  ret i64 %v }
define i64 @closed(i64 %x) { %v = call i64 @private_stack(i64 %x)
  %r = call i64 @leaf(i64 %v)
  ret i64 %r }
define i64 @aliased(i64 %x) { %v = call i64 @closed_alias(i64 %x)
  ret i64 %v }
define weak i64 @weak_leaf(i64 %x) { ret i64 %x }
define i64 @caller_weak(i64 %x) { %v = call i64 @weak_leaf(i64 %x)
  ret i64 %v }
define i64 @caller_weak_alias(i64 %x) { %v = call i64 @weak_alias(i64 %x)
  ret i64 %v }
define i64 @external(i64 %x) { %v = call i64 @native(i64 %x)
  ret i64 %v }
define i64 @caller_external(i64 %x) { %v = call i64 @external(i64 %x)
  ret i64 %v }
define i64 @read_global() { %v = load i64, ptr @outside
  ret i64 %v }
define i64 @caller_global() { %v = call i64 @read_global()
  ret i64 %v }
define i64 @numeric_pointer(i64 %x) { %p = inttoptr i64 %x to ptr
  %v = load i64, ptr %p
  ret i64 %v }
define i64 @pointer_parameter(ptr %p) { ret i64 0 }
define i64 @caller_pointer() { %a = alloca i64
  %v = call i64 @pointer_parameter(ptr %a)
  ret i64 %v }
define i64 @stack_escape(i64 %x) { %a = alloca i64
  store ptr %a, ptr @outside
  ret i64 %x }
define i64 @mixed_stack(i1 %choose, i64 %x) { %a = alloca i64
  %p = select i1 %choose, ptr %a, ptr @outside
  store i64 %x, ptr %p
  ret i64 %x }
define i64 @task() { %p = call ptr @llvm.thread.pointer()
  %v = ptrtoint ptr %p to i64
  ret i64 %v }
define i64 @caller_task() { %v = call i64 @task()
  ret i64 %v }
define i64 @indirect(i64 %p) { %fn = inttoptr i64 %p to ptr
  %v = call i64 %fn()
  ret i64 %v }
define i64 @assembly(i64 %x) { %v = call i64 asm "", "=r,0"(i64 %x)
  ret i64 %v }
define i64 @annotated(i64 %x) !ebpfos.verifier.scope !0 { ret i64 %x }
define i64 @caller_annotated(i64 %x) { %v = call i64 @annotated(i64 %x)
  ret i64 %v }
define i64 @recursive_a(i64 %x) { %v = call i64 @recursive_b(i64 %x)
  ret i64 %v }
define i64 @recursive_b(i64 %x) { %v = call i64 @recursive_a(i64 %x)
  ret i64 %v }
define i64 @bad_cycle_a(i64 %x) { %v = call i64 @bad_cycle_b(i64 %x)
  ret i64 %v }
define i64 @bad_cycle_b(i64 %x) { %v = call i64 @bad_cycle_a(i64 %x)
  store i64 %v, ptr @outside
  ret i64 %v }
!0 = !{!"D"}
''')
        subprocess.run(['opt-18','-passes=verify',str(source),'-disable-output'],check=True)
        names=['leaf','private_stack','closed','aliased','weak_leaf','caller_weak','caller_weak_alias','external','caller_external',
               'read_global','caller_global','numeric_pointer','pointer_parameter',
               'caller_pointer','stack_escape','mixed_stack','task','caller_task','indirect','assembly','annotated',
               'caller_annotated','recursive_a','recursive_b','bad_cycle_a','bad_cycle_b']
        packed=work/'bodies.ll.gz';packed.write_bytes(gzip.compress(source.read_bytes(),mtime=0))
        before=hashlib.sha256(packed.read_bytes()).hexdigest()
        manifest=work/'inputs.tsv';manifest.write_text(''.join(
            f'{index}\t{name}\t{packed}\n' for index,name in enumerate(names)))
        rows=[json.loads(line) for line in subprocess.check_output(
            [str(tool),'--records',str(manifest)],text=True).splitlines()]
        by={row['function']:row for row in rows}
        positive={'leaf','private_stack','closed','aliased','weak_leaf','recursive_a','recursive_b'}
        assert {name for name,row in by.items() if row['scope_closed_scalar_candidate']}==positive,rows
        assert by['caller_weak']['scope_closed_scalar_stop']==by['caller_weak_alias']['scope_closed_scalar_stop']=='interposable_call'
        assert by['private_stack']['scope_private_stack_accesses']==2
        assert by['closed']['scope_defined_calls']==2
        assert by['leaf']['scope_body_without_narrowing']
        assert not by['private_stack']['scope_body_without_narrowing']
        assert by['caller_external']['scope_closed_scalar_local_stop']==''
        assert by['caller_external']['scope_closed_scalar_stop']=='unsupported_defined_callee'
        assert by['task']['scope_closed_scalar_stop']=='unlisted_intrinsic'
        assert by['numeric_pointer']['scope_closed_scalar_stop']=='nonprivate_memory'
        assert by['annotated']['verifier_scope_options']==['D']
        assert hashlib.sha256(packed.read_bytes()).hexdigest()==before
        assert not list(work.glob('*.bc'))
    print('26 LLVM body controls: private stack, closed/aliased calls, cycles, unsupported callee propagation, context/native/indirect calls and shared memory; input bytes unchanged')


if __name__=='__main__':main()
