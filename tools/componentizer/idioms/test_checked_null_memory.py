#!/usr/bin/env python3
"""Bulk addresses are guarded before access; zero length observes no address."""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess

SOURCE = '''
declare void @llvm.memset.p0.i64(ptr, i8, i64, i1 immarg)
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)
declare void @llvm.memmove.p0.p0.i64(ptr, ptr, i64, i1 immarg)
declare void @llvm.memcpy.inline.p0.p0.i64(ptr, ptr, i64 immarg, i1 immarg)
declare void @llvm.memset.element.unordered.atomic.p0.i64(ptr, i8, i64, i32 immarg)
define void @bulk_set(ptr %p) {
 call void @llvm.memset.p0.i64(ptr %p,i8 0,i64 24,i1 false)
 ret void
}
define void @bulk_copy(ptr %p,ptr %q) {
 call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr %q,i64 16,i1 false)
 ret void
}
define void @bulk_inline(ptr %p,ptr %q) {
 call void @llvm.memcpy.inline.p0.p0.i64(ptr %p,ptr %q,i64 16,i1 false)
 ret void
}
define void @bulk_atomic(ptr %p) {
 call void @llvm.memset.element.unordered.atomic.p0.i64(ptr align 8 %p,i8 0,i64 16,i32 8)
 ret void
}
define void @bulk_move(ptr %p) {
 call void @llvm.memmove.p0.p0.i64(ptr %p,ptr %p,i64 16,i1 true)
 ret void
}
define void @bulk_dynamic(ptr %p,ptr %q,i64 %n) {
 call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr %q,i64 %n,i1 false)
 ret void
}
define void @bulk_dynamic_null(i64 %n) {
 call void @llvm.memset.p0.i64(ptr null,i8 0,i64 %n,i1 false)
 ret void
}
define void @bulk_zero() {
 call void @llvm.memcpy.p0.p0.i64(ptr null,ptr undef,i64 0,i1 false)
 ret void
}
define void @bulk_null() {
 call void @llvm.memset.p0.i64(ptr null,i8 0,i64 8,i1 false)
 ret void
}
define void @bulk_guarded(ptr %p,ptr %q,i64 %n) {
 %a=icmp eq ptr %p,null
 %b=icmp eq ptr %q,null
 %bad=or i1 %a,%b
 br i1 %bad,label %end,label %use
use:
 call void @llvm.memcpy.p0.p0.i64(ptr %p,ptr %q,i64 %n,i1 false)
 br label %end
end:
 ret void
}
define void @bulk_then_scalar(ptr %p) {
 call void @llvm.memset.p0.i64(ptr %p,i8 0,i64 24,i1 false)
 store volatile i64 1,ptr %p
 ret void
}
define void @bulk_stack(ptr %p,i64 %n) {
 %local=alloca [16 x i8]
 call void @llvm.memset.p0.i64(ptr %local,i8 0,i64 %n,i1 false)
 ret void
}
'''


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--btf',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(args.btf.resolve()))
    commands=[]
    def run(label,argv,success=True):
        argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True,text=True)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        (args.out/(label+'.log.gz')).write_bytes(gzip.compress((r.stdout+r.stderr).encode()))
        assert (r.returncode==0)==success,(label,r.stderr)
        return r.stdout
    (args.out/'memory.ll').write_text(SOURCE)
    run('link',['llvm-link-18',args.input,args.out/'memory.ll','-o',args.out/'input.bc'])
    command=['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-checked-null-uses,verify']
    first=json.loads(run('guards',[*command,args.out/'input.bc','-o',args.out/'guards.bc']))
    rows={r['function']:r for r in first['functions']}
    expected={'bulk_set':(1,0),'bulk_copy':(2,0),'bulk_inline':(2,0),
        'bulk_atomic':(1,0),'bulk_move':(1,0),'bulk_dynamic':(2,1),
        'bulk_dynamic_null':(1,1),'bulk_zero':(0,0),'bulk_null':(1,0),
        'bulk_guarded':(0,0),'bulk_then_scalar':(1,0),'bulk_stack':(0,0)}
    for name,(checks,lengths) in expected.items():
        r=rows[name]
        assert (r['inserted_checks'],r['memory_length_guards'])==(checks,lengths),(name,r)
        assert r['added_ir_conditional_branches']==checks+lengths,r
    ir=run('ir',['llvm-dis-18',args.out/'guards.bc','-o','-'])
    for name in ['bulk_set','bulk_copy','bulk_then_scalar','bulk_dynamic']:
        body=re.search(r'define void @'+name+r'\b.*?\n}',ir,re.S)[0]
        assert body.index('icmp eq ptr')<body.index('call void @llvm.mem'),name
    body=re.search(r'define void @bulk_dynamic\b.*?\n}',ir,re.S)[0]
    assert body.index('memory.nonempty = icmp ne')<body.index('icmp eq ptr'),body
    repeat=json.loads(run('repeat',[*command,args.out/'guards.bc','-o',args.out/'repeat.bc']))
    assert repeat['checked_null_uses']==0 and repeat['memory_length_guards']==0,repeat
    run('unchanged',['llvm-diff-18',args.out/'guards.bc',args.out/'repeat.bc'])
    for name,operand in [('undef','undef'),('poison','poison')]:
        file=args.out/(name+'.ll')
        file.write_text('declare void @llvm.memset.p0.i64(ptr,i8,i64,i1 immarg)\ndefine void @bad(ptr %p) { call void @llvm.memset.p0.i64(ptr %p,i8 0,i64 '+operand+',i1 false)\nret void }\n')
        run(name+'-link',['llvm-link-18',args.input,file,'-o',args.out/(name+'.bc')])
        run(name,[*command,args.out/(name+'.bc'),'-disable-output'],False)
    (args.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
    (args.out/'counts.json').write_text(json.dumps(dict(cases=len(expected)+2,passed=True,
        zero_length_null_preserved=True,repeat_unchanged=True)))
    print(json.dumps(dict(cases=len(expected)+2,passed=True)))


if __name__=='__main__':
    main()
