#!/usr/bin/env python3
"""Check proof-first NULL guards and their per-function static cost counters."""
import argparse
import json
import os
import re
from pathlib import Path
import subprocess

SOURCE = r'''
typedef unsigned long word;
struct object { word value; };
word join(struct object *a, struct object *b, int choose) {
  if (!a || !b) return 0;
  struct object *p = choose ? a : b;
  return p->value;
}
word open_join(struct object *a, struct object *b, int choose) {
  if (!a) return 0;
  return (choose ? a : b)->value;
}
__attribute__((pure,noinline)) word unproved(struct object *p) { return p->value; }
word transitive(struct object *p) { return unproved(p); }
word source_guard(struct object *p) { return p ? p->value : 0; }
word checked(struct object *p __attribute__((btf_decl_tag("arg:nonnull")))) {
  return p->value;
}
word trusted(struct object *p __attribute__((btf_decl_tag("arg:trusted")))) {
  return p->value;
}
word nullable(struct object *p __attribute__((btf_decl_tag("arg:trusted"),
    btf_decl_tag("arg:nullable")))) { return p->value; }
__attribute__((nonnull(1))) word optimizer_only(struct object *p) {
  return p->value;
}
word literal_null(void) { return *(volatile word *)0; }
__attribute__((weak,noinline)) void required(struct object *p
    __attribute__((btf_decl_tag("arg:nonnull")))) {
  *(volatile word *)&p->value=1;
}
void known_null_call(void) { required((struct object *)0); }
void joined_null_call(struct object *p, int choose) { required(choose ? p : 0); }
void joined_nonnull_call(struct object *p, struct object *q, int choose) {
  required(choose ? p : q);
}
void guarded_join_call(struct object *p, int choose) {
  struct object *value = choose ? p : 0;
  if (value) required(value);
}
void *remote_cpu(void *p,unsigned cpu) {
  return ((void *(*)(void *,unsigned))153)(p,cpu);
}
void *current_cpu(void *p) { return ((void *(*)(void *))154)(p); }
void *checked_cpu(void *p,unsigned cpu) {
  return p ? ((void *(*)(void *,unsigned))153)(p,cpu) : 0;
}
void *wrong_cpu_abi(void *p,unsigned long cpu) {
  return ((void *(*)(void *,unsigned long))153)(p,cpu);
}
'''

OFFSETS = r'''
%guard.object = type { i64, [2 x i64] }
define i64 @optional_offset(ptr %p) {
entry:
  %field = getelementptr inbounds %guard.object, ptr %p, i64 0, i32 1, i64 0
  %null = icmp eq ptr %p, null
  br i1 %null, label %end, label %read
read:
  %value = load i64, ptr %field
  br label %end
end:
  %result = phi i64 [ 0, %entry ], [ %value, %read ]
  ret i64 %result
}
define i64 @required_offset(ptr %p) {
  %field = getelementptr inbounds %guard.object, ptr %p, i64 0, i32 1, i64 0
  %value = load i64, ptr %field
  ret i64 %value
}
define i64 @zero_alias_offset(ptr %p) {
  %alias = getelementptr i8, ptr %p, i64 0
  %field = getelementptr i64, ptr %alias, i64 1
  %value = load i64, ptr %field
  ret i64 %value
}
define i64 @nested_offset(ptr %p) {
entry:
  %array = getelementptr inbounds %guard.object, ptr %p, i64 0, i32 1
  %field = getelementptr inbounds [2 x i64], ptr %array, i64 0, i64 1
  %null = icmp eq ptr %p, null
  br i1 %null, label %end, label %read
read:
  %value = load i64, ptr %field
  br label %end
end:
  %result = phi i64 [ 0, %entry ], [ %value, %read ]
  ret i64 %result
}
define ptr @phi_offset(ptr %p, i1 %choose) {
entry:
  %field = getelementptr inbounds %guard.object, ptr %p, i64 0, i32 1, i64 0
  br i1 %choose, label %a, label %b
a:
  br label %end
b:
  br label %end
end:
  %result = phi ptr [ %field, %a ], [ null, %b ]
  ret ptr %result
}
define i64 @shared_offset(ptr %p, i1 %choose) {
entry:
  %field = getelementptr inbounds %guard.object, ptr %p, i64 0, i32 1, i64 0
  %null = icmp eq ptr %p, null
  br i1 %null, label %end, label %select
select:
  br i1 %choose, label %a, label %b
a:
  %va = load i64, ptr %field
  br label %end
b:
  %vb = load i64, ptr %field
  br label %end
end:
  %result = phi i64 [ 0, %entry ], [ %va, %a ], [ %vb, %b ]
  ret i64 %result
}
define ptr @returned_offset(ptr %p) {
  %field = getelementptr inbounds %guard.object, ptr %p, i64 0, i32 1, i64 0
  ret ptr %field
}
'''

SCOPES = r'''
declare void @bpf_preempt_disable() section ".ksyms"
declare void @bpf_preempt_enable() section ".ksyms"
declare void @bpf_rcu_read_lock() section ".ksyms"
declare void @bpf_rcu_read_unlock() section ".ksyms"
declare void @scope_unknown()
@scope_global = internal global i64 0
define i64 @scope_adjacent(ptr %p) {
  call void @bpf_preempt_disable()
  call void @bpf_rcu_read_lock()
  %v = load i64, ptr %p
  call void @bpf_rcu_read_unlock()
  call void @bpf_preempt_enable()
  ret i64 %v
}
define i64 @scope_memory_barrier(ptr %p) {
  call void @bpf_preempt_disable()
  store volatile i64 1, ptr @scope_global
  %v = load i64, ptr %p
  call void @bpf_preempt_enable()
  ret i64 %v
}
define i64 @scope_opaque_barrier(ptr %p) {
  call void @bpf_preempt_disable()
  call void @scope_unknown()
  %v = load i64, ptr %p
  call void @bpf_preempt_enable()
  ret i64 %v
}
define i64 @scope_loaded_pointer(ptr %slot) {
  call void @bpf_preempt_disable()
  %p = load ptr, ptr %slot
  %v = load i64, ptr %p
  call void @bpf_preempt_enable()
  ret i64 %v
}
define i64 @scope_optional_path(ptr %p, i1 %choose) {
  call void @bpf_preempt_disable()
  br i1 %choose, label %read, label %end
read:
  %v = load i64, ptr %p
  br label %end
end:
  %result = phi i64 [0, %0], [%v, %read]
  call void @bpf_preempt_enable()
  ret i64 %result
}
'''


def main():
    parser=argparse.ArgumentParser(__doc__)
    for name in ('plugin','image','input','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--before-plugin',type=Path)
    parser.add_argument('--expect-stock-exception',action='store_true')
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    commands=[];env=dict(os.environ,EBPFOS_TYPE_BTF=str(args.image.resolve()))
    def run(label,argv):
        argv=list(map(str,argv));result=subprocess.run(argv,env=env,capture_output=True,text=True)
        (args.out/(label+'.log')).write_text(result.stdout+result.stderr)
        commands.append(dict(argv=argv,rc=result.returncode))
        (args.out/'commands.json').write_text(json.dumps(commands))
        result.check_returncode();return result.stdout
    (args.out/'source.c').write_text(SOURCE)
    run('compile',['clang-18','-target','bpf','-O1','-g','-fshort-wchar','-fno-delete-null-pointer-checks',
        '-Xclang','-disable-llvm-passes','-emit-llvm','-c',args.out/'source.c',
        '-o',args.out/'source.raw.bc'])
    # Keep the deliberately NULL actual at its checked call boundary; normal
    # optimization specializes away that formal before the pass under test.
    run('promote',['opt-18','-passes=function(mem2reg),verify',args.out/'source.raw.bc',
        '-o',args.out/'source.bc'])
    # Borrow an actual original module's matching-image descriptor bindings.
    # No program is loaded or executed by these compiler controls.
    run('link',['llvm-link-18',args.input,args.out/'source.bc','-o',args.out/'input.bc'])
    command=['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-checked-null-uses,verify']
    result=json.loads(run('guards',[*command,args.out/'input.bc','-o',args.out/'guards.bc']))
    rows={row['function']:row for row in result['functions']}
    expected={'join':0,'open_join':1,'unproved':1,'source_guard':0,'checked':0,
        'trusted':0,'nullable':1,'optimizer_only':1,'literal_null':1,'required':0,
        'known_null_call':0,'joined_null_call':0,'joined_nonnull_call':1,
        'guarded_join_call':0,'remote_cpu':1,'current_cpu':1,
        'checked_cpu':0,'wrong_cpu_abi':0,'transitive':0}
    for name,count in expected.items():
        assert rows[name]['inserted_checks']==count,(name,rows[name])
        assert rows[name]['runtime_cycles'] is None,rows[name]
        assert rows[name]['added_ir_conditional_branches']==count,rows[name]
        assert rows[name]['added_ir_terminal_calls']==count,rows[name]
    assert rows['literal_null']['added_ir_comparisons']==0,rows['literal_null']
    assert rows['known_null_call']['null_contract_conflicts']==1,rows['known_null_call']
    assert rows['joined_null_call']['null_contract_conflicts']==1,rows['joined_null_call']
    assert rows['joined_nonnull_call']['null_contract_conflicts']==0,rows['joined_nonnull_call']
    assert rows['guarded_join_call']['null_contract_conflicts']==0,rows['guarded_join_call']
    # Keep select and cyclic PHI spellings explicit: the real syscall failure
    # carries one NULL argument in each form before the native boundary.
    null_joins = args.out/'null-joins.ll'
    null_joins.write_text('''
declare void @required(ptr)
define void @select_null_call(ptr %p, i1 %choose) {
  %value = select i1 %choose, ptr %p, ptr null
  call void @required(ptr %value)
  ret void
}
define void @dead_null_arm(ptr %p) {
  %value = select i1 true, ptr %p, ptr null
  call void @required(ptr %value)
  ret void
}
define void @cyclic_null_call(ptr %p, i1 %again) {
entry:
  br label %loop
loop:
  %value = phi ptr [ null, %entry ], [ %p, %next ]
  call void @required(ptr %value)
  br i1 %again, label %next, label %done
next:
  br label %loop
done:
  ret void
}
''')
    run('null-join-link',['llvm-link-18',args.out/'input.bc',null_joins,'-o',args.out/'null-joins.bc'])
    joins=json.loads(run('null-join-guards',[*command,args.out/'null-joins.bc','-o',args.out/'null-join-guards.bc']))
    joined={row['function']:row for row in joins['functions']}
    for name in ['select_null_call','cyclic_null_call']:
        assert joined[name]['inserted_checks']==0 and joined[name]['null_contract_conflicts']==1,joined[name]
    assert joined['dead_null_arm']['inserted_checks']==1 and joined['dead_null_arm']['null_contract_conflicts']==0,joined['dead_null_arm']
    assert sum(row['inserted_checks']for row in rows.values())==result['checked_null_uses']
    repeat=json.loads(run('repeat',[*command,args.out/'guards.bc','-o',args.out/'repeat.bc']))
    assert repeat['checked_null_uses']==0,repeat
    assert all(row['inserted_checks']==0 for row in repeat['functions']),repeat
    run('unchanged',['llvm-diff-18',args.out/'guards.bc',args.out/'repeat.bc'])
    ir=run('guard-ir',['llvm-dis-18',args.out/'guards.bc','-o','-'])
    (args.out/'scopes.ll').write_text(SCOPES)
    run('scope-link',['llvm-link-18',args.input,args.out/'scopes.ll','-o',args.out/'scope-input.bc'])
    scoped=json.loads(run('scope-guards',[*command,args.out/'scope-input.bc','-o',args.out/'scope-guards.bc']))
    scoped_rows={row['function']:row for row in scoped['functions']}
    for name,count in dict(scope_adjacent=1,scope_memory_barrier=0,
            scope_opaque_barrier=0,scope_loaded_pointer=1,scope_optional_path=0).items():
        assert scoped_rows[name]['argument_checks_before_scopes']==count,(name,scoped_rows[name])
    scope_ir=run('scope-ir',['llvm-dis-18',args.out/'scope-guards.bc','-o','-'])
    body=re.search(r'define i64 @scope_adjacent\b.*?\n}',scope_ir,re.S)[0]
    assert body.index('icmp eq ptr %p, null')<body.index('call void @bpf_preempt_disable()')
    optional=re.search(r'define i64 @scope_optional_path\b.*?\n}',scope_ir,re.S)[0]
    assert optional.index('br i1 %choose')<optional.index('icmp eq ptr %p, null')
    scoped_again=json.loads(run('scope-repeat',[*command,args.out/'scope-guards.bc','-o',args.out/'scope-repeat.bc']))
    assert scoped_again['checked_null_uses']==0,scoped_again
    run('scope-unchanged',['llvm-diff-18',args.out/'scope-guards.bc',args.out/'scope-repeat.bc'])
    assert ('call void @bpf_throw('in ir)==args.expect_stock_exception
    if args.expect_stock_exception:
        assert 'i64 -14)'in ir,'exception cookie is -EFAULT'
        groups=dict(re.findall(r'^attributes #(\d+) = (.*)$',ir,re.M))
        for name in ['unproved','transitive']:
            header=re.search(r'^define[^\n]*@'+name+r'\([^\n]*#(\d+)',ir,re.M)
            assert header and all(x not in groups[header[1]] for x in ['nounwind','willreturn','memory(read)','memory(none)']),name

        original=run('input-ir',['llvm-dis-18',args.out/'input.bc','-o','-'])
        assert '@bpf_throw('not in original
        compatible=args.out/'compatible.ll'
        compatible.write_text(original+'\ndeclare void @bpf_throw(i64) noreturn nounwind memory(none)\n')
        run('compatible',[*command,compatible,'-o',args.out/'compatible.bc'])
        compatible_ir=run('compatible-ir',['llvm-dis-18',args.out/'compatible.bc','-o','-'])
        declaration=re.search(r'^declare[^\n]*@bpf_throw[^\n]*$',compatible_ir,re.M)[0]
        assert 'noreturn'not in declaration and 'memory(none)'not in declaration,declaration
        run('compatible-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',args.out/'compatible.bc','-o',args.out/'compatible.o'])

        for name,body in [('wrong-cookie','declare void @bpf_throw(i32)'),
                          ('local-definition','define void @bpf_throw(i64 %cookie) { ret void }'),
                          ('callback','@callback_slot = global ptr @unproved'),
                          ('callback-callee','@callback_slot = global ptr @transitive')]:
            source=args.out/(name+'.ll');source.write_text(original+'\n'+body+'\n')
            argv=[*command,str(source),'-o',str(args.out/(name+'.bc'))]
            rejected=subprocess.run(argv,env=env,capture_output=True,text=True)
            (args.out/(name+'.log')).write_text(rejected.stdout+rejected.stderr)
            commands.append(dict(argv=argv,rc=rejected.returncode))
            assert rejected.returncode,'a conflicting declaration or callback must retain the prior exit'
            assert 'checked NULL uses require the existing terminal UD2 descriptor'in rejected.stderr,name
        (args.out/'commands.json').write_text(json.dumps(commands))
    (args.out/'offsets.ll').write_text(OFFSETS)
    run('offset-link',['llvm-link-18',args.input,args.out/'offsets.ll',
        '-o',args.out/'offset-input.bc'])
    offsets=json.loads(run('offset-guards',[*command,args.out/'offset-input.bc',
        '-o',args.out/'offset-guards.bc']))
    offset_rows={row['function']:row for row in offsets['functions']}
    expected_offsets={'optional_offset':(0,1),'nested_offset':(0,2),
        'required_offset':(1,0),'zero_alias_offset':(1,0),'phi_offset':(1,0),'shared_offset':(1,0),
        'returned_offset':(1,0)}
    for name,(checks,sunk) in expected_offsets.items():
        row=offset_rows[name]
        assert (row['inserted_checks'],row['sunk_address_computations'])==(checks,sunk),(name,row)
    offset_repeat=json.loads(run('offset-repeat',[*command,args.out/'offset-guards.bc',
        '-o',args.out/'offset-repeat.bc']))
    assert offset_repeat['checked_null_uses']==offset_repeat['sunk_address_computations']==0,offset_repeat
    assert offset_repeat['address_dependencies']==0,offset_repeat
    run('offset-unchanged',['llvm-diff-18',args.out/'offset-guards.bc',args.out/'offset-repeat.bc'])
    # The identity belongs to the checked use, not to the original argument:
    # its NULL observations and optional path must keep their original value.
    offset_ir=run('offset-ir',['llvm-dis-18',args.out/'offset-guards.bc','-o','-'])
    optional=re.search(r'define i64 @optional_offset\b.*?\n}',offset_ir,re.S)[0]
    assert 'icmp eq ptr %p, null' in optional,optional
    assert 'asm sideeffect "", "=r,0"(ptr %p)' in optional,optional
    assert optional.index('label %read')<optional.index('asm sideeffect'),optional
    assert offset_rows['optional_offset']['address_dependencies']==1,offset_rows
    assert offset_rows['nested_offset']['address_dependencies']==1,offset_rows
    assert offset_rows['zero_alias_offset']['address_dependencies']==1,offset_rows
    # An unused native formal can legally receive poison after IPO. Its new
    # boundary check must refuse, rather than introduce a poison branch that
    # subsequent optimization can hide from both the verifier and late audit.
    undefined_cases = [
        ('poison-call', 'call void @required(ptr poison)'),
        ('undef-call', 'call void @required(ptr undef)'),
        ('poison-selector', '%p=call ptr inttoptr(i64 154 to ptr)(ptr poison)'),
        ('undef-selector', '%p=call ptr inttoptr(i64 154 to ptr)(ptr undef)'),
        ('poison-load', '%v=load volatile i64,ptr poison'),
        ('undef-load', '%v=load volatile i64,ptr undef'),
    ]
    for name, body in undefined_cases:
        source=args.out/(name+'.ll')
        source.write_text('declare void @required(ptr)\ndefine void @undefined_fixture() {\n'+body+'\nret void\n}\n')
        inp=args.out/(name+'-input.bc');out=args.out/(name+'-after.bc')
        run(name+'-link',['llvm-link-18',args.out/'input.bc',source,'-o',inp])
        if args.before_plugin:
            before=args.out/(name+'-before.bc')
            run(name+'-before',['opt-18','-load-pass-plugin='+str(args.before_plugin.resolve()),
                '-passes=ebpfos-checked-null-uses,verify',inp,'-o',before])
            before_ir=run(name+'-before-ir',['llvm-dis-18',before,'-o','-'])
            assert re.search(r'br i1 (poison|undef),',before_ir),name
        argv=[*map(str,command),str(inp),'-o',str(out)]
        refused=subprocess.run(argv,env=env,capture_output=True,text=True)
        (args.out/(name+'.log')).write_text(refused.stdout+refused.stderr)
        commands.append(dict(argv=argv,rc=refused.returncode))
        assert refused.returncode and 'undefined pointer requires a defined source operand'in refused.stderr,(name,refused.stderr)
        # opt can create an empty -o destination before reporting the error;
        # the pipeline must honor its nonzero status, not file existence.
        assert not out.exists() or not out.stat().st_size,name+' published a refused rewrite'
    allowed=args.out/'unobserved.ll'
    allowed.write_text('''
declare void @unobserved(ptr)
declare void @llvm.dbg.value(metadata,metadata,metadata)
define void @unobserved_actual() { call void @unobserved(ptr poison)
 ret void }
define void @unreachable_undefined() {
 br i1 false,label %dead,label %end
dead:
 %v=load volatile i64,ptr poison
 br label %end
end:
 ret void }
''')
    inp=args.out/'unobserved-input.bc'
    run('unobserved-link',['llvm-link-18',args.input,allowed,'-o',inp])
    allowed_result=json.loads(run('unobserved',[*command,inp,'-o',args.out/'unobserved-after.bc']))
    assert allowed_result['checked_null_uses']==0,allowed_result
    (args.out/'commands.json').write_text(json.dumps(commands))
    # A failed use can precede a destroy in the same source block. Outgoing
    # state of that old block would miss the live iterator at the new exit.
    declarations='''
declare i32 @bpf_iter_num_new(ptr,i32,i32) section ".ksyms"
declare void @bpf_iter_num_destroy(ptr) section ".ksyms"
declare void @escape(ptr)
declare void @llvm.lifetime.start.p0(i64 immarg,ptr nocapture)
declare void @llvm.lifetime.end.p0(i64 immarg,ptr nocapture)
'''
    allocate='%a=alloca [2 x i64],align 8\n %b=getelementptr i64,ptr %a,i64 1\n'
    first='%n=call i32 @bpf_iter_num_new(ptr %a,i32 0,i32 16)\n'
    second='%m=call i32 @bpf_iter_num_new(ptr %b,i32 0,i32 16)\n'
    destroy_a='call void @bpf_iter_num_destroy(ptr %a)\n'
    destroy_b='call void @bpf_iter_num_destroy(ptr %b)\n'
    read='%v=load i64,ptr %p\n'
    cases=[
        ('before-start',read+first+destroy_a+'ret i64 %v',0,0),
        ('two-live',first+second+read+destroy_b+destroy_a+'ret i64 %v',2,0),
        ('destroyed-inner',first+second+destroy_b+read+destroy_a+'ret i64 %v',1,0),
        ('released',first+destroy_a+read+'ret i64 %v',0,0),
        ('sequential',first+read+destroy_a+second+
            '%w=load i64,ptr %other\n'+destroy_b+'%sum=add i64 %v,%w\nret i64 %sum',2,0),
        ('conditional','br i1 %q,label %init,label %use\ninit:\n'+first+
            'br label %use\nuse:\n'+read+'br i1 %q,label %clean,label %end\nclean:\n'+
            destroy_a+'br label %end\nend:\nret i64 %v',0,1),
        ('escaped',first+'call void @escape(ptr %a)\n'+read+destroy_a+'ret i64 %v',0,1),
        ('source-lifetime','call void @llvm.lifetime.start.p0(i64 16,ptr %a)\n'+
            first+read+destroy_a+'call void @llvm.lifetime.end.p0(i64 16,ptr %a)\nret i64 %v',0,1),
    ]
    for name,body,releases,unresolved in cases:
        source=args.out/('iterator-'+name+'.ll')
        source.write_text(declarations+'\ndefine i64 @iterator_fixture(ptr %p,ptr %other,i1 %q) {\nentry:\n'+allocate+body+'\n}\n')
        inp=args.out/('iterator-'+name+'-input.bc')
        out=args.out/('iterator-'+name+'-after.bc')
        run('iterator-'+name+'-link',['llvm-link-18',args.input,source,'-o',inp])
        counters=json.loads(run('iterator-'+name,[*command,inp,'-o',out]))
        row=next(r for r in counters['functions']if r['function']=='iterator_fixture')
        assert row['iterator_failure_releases']==releases,(name,row)
        assert row['unresolved_iterator_failures']==unresolved,(name,row)
        repeat=args.out/('iterator-'+name+'-repeat.bc')
        again=json.loads(run('iterator-'+name+'-repeat',[*command,out,'-o',repeat]))
        assert again['checked_null_uses']==again['iterator_failure_releases']==0,(name,again)
        run('iterator-'+name+'-unchanged',['llvm-diff-18',out,repeat])
    print(json.dumps(dict(controls=len(expected)+len(expected_offsets),scope_controls=5,repeat_insertions=0,
        iterator_controls=len(cases),undefined_refusals=len(undefined_cases),unobserved_controls=2,
        stock_exception=args.expect_stock_exception,kvm_run=False)))


if __name__=='__main__':main()
