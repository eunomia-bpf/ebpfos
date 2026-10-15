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


def main():
    parser=argparse.ArgumentParser(__doc__)
    for name in ('plugin','image','input','out'):
        parser.add_argument('--'+name,type=Path,required=True)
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
        'known_null_call':0,'remote_cpu':1,'current_cpu':1,
        'checked_cpu':0,'wrong_cpu_abi':0,'transitive':0}
    for name,count in expected.items():
        assert rows[name]['inserted_checks']==count,(name,rows[name])
        assert rows[name]['runtime_cycles'] is None,rows[name]
        assert rows[name]['added_ir_conditional_branches']==count,rows[name]
        assert rows[name]['added_ir_terminal_calls']==count,rows[name]
    assert rows['literal_null']['added_ir_comparisons']==0,rows['literal_null']
    assert rows['known_null_call']['null_contract_conflicts']==1,rows['known_null_call']
    assert sum(row['inserted_checks']for row in rows.values())==result['checked_null_uses']
    repeat=json.loads(run('repeat',[*command,args.out/'guards.bc','-o',args.out/'repeat.bc']))
    assert repeat['checked_null_uses']==0,repeat
    assert all(row['inserted_checks']==0 for row in repeat['functions']),repeat
    run('unchanged',['llvm-diff-18',args.out/'guards.bc',args.out/'repeat.bc'])
    ir=run('guard-ir',['llvm-dis-18',args.out/'guards.bc','-o','-'])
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
    print(json.dumps(dict(controls=len(expected),repeat_insertions=0,
        stock_exception=args.expect_stock_exception,kvm_run=False)))


if __name__=='__main__':main()
