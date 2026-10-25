#!/usr/bin/env python3
"""Check direct/changed-only compilation and optionally run the NULL fault in KVM."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
SOURCE='''
target datalayout = "e-p:64:64-i64:64-n32:64"
@g = external global i64, section ".ksyms"
@flag = external global i64
@nr_cpu_ids = external global i32, section ".ksyms"
define i64 @null_changed(ptr %p) {
  %v = load volatile i64, ptr %p
  ret i64 %v
}
define i64 @null_unchanged(ptr %p) {
  %v = load volatile i64, ptr %p
  ret i64 %v
}
define i64 @source_guard(ptr %p) {
  %q = icmp eq ptr %p, null
  br i1 %q, label %empty, label %read
read:
  %v = load volatile i64, ptr %p
  ret i64 %v
empty:
  ret i64 0
}
'''
for _name in ['word_changed','word_unchanged']:
    SOURCE+='''define i64 @NAME(i64 %index) {
  %p = getelementptr i64, ptr @g, i64 %index
  %v = load volatile i64, ptr %p
  ret i64 %v
}
'''.replace('NAME',_name)
for _name in ['loop_changed','loop_unchanged']:
    SOURCE+='''define i64 @NAME() {
entry:
  br label %loop
loop:
  %v = load volatile i64, ptr @flag
  %q = icmp eq i64 %v, 0
  br i1 %q, label %end, label %loop
end:
  ret i64 %v
}
'''.replace('NAME',_name)
for _name in ['typed_changed','typed_unchanged']:
    SOURCE+='''define i64 @NAME(i64 %index) {
  %p = getelementptr i8, ptr @nr_cpu_ids, i64 %index
  %v = load volatile i32, ptr %p, align 1
  %r = zext i32 %v to i64
  ret i64 %r
}
'''.replace('NAME',_name)

GUEST_SOURCE='''
#define SEC(x) __attribute__((section(x),used))
#define uint_field(name,n) int (*name)[n]
#define type_field(name,t) t *name
struct { uint_field(type,1); uint_field(max_entries,1);
  type_field(key,int); type_field(value,unsigned long); } values SEC(".maps");
SEC("syscall") unsigned long changed_read(void *ctx) {
  int key=0;
  unsigned long *p=((void *(*)(void *,void *))1)(&values,&key);
  return *p;
}
char _license[] SEC("license")="GPL";
'''


def bodies(text):
    return {m[1]:m[0]for m in re.finditer(r'^define [^\n]*@([\w.$]+)\([^\n]*\).*?^}',text,re.M|re.S)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tools','bindings','vmlinux','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--image',type=Path)
    p.add_argument('--loader',type=Path)
    p.add_argument('--expect-terminal-refusal',action='store_true',
                   help='image has terminal KOperations rather than stock ORC exceptions; test_run must refuse both paths')
    a=p.parse_args()
    a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.vmlinux.resolve()))
    commands=[];rows=[]
    def run(label,argv,ok=True):
        argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        (a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr))
        (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        if ok:r.check_returncode()
        return r
    def dis(path):
        return run(path.stem+'-dis',['llvm-dis-18',path,'-o','-']).stdout.decode()
    source=a.work/'source.ll';source.write_text(SOURCE)
    bound=a.work/'bound.bc'
    run('bind',['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),
                '-passes=ebpfos-koperation-bindings,verify',source,'-o',bound])
    before=bodies(dis(bound))
    plugins=['-load-pass-plugin='+str((a.tools/(name+'.so')).resolve())
             for name in ['null-checks','global-bounds','percpu-bounds','loop-counts']]
    passes='ebpfos-checked-null-uses,ebpfos-checked-global-words,ebpfos-checked-percpu-arrays,ebpfos-checked-loop-backedges,verify'
    for name in ['', 'null_changed','source_guard','word_changed','loop_changed','typed_changed']:
        label=name or 'direct';target=a.work/(label+'.bc')
        run(label,['opt-18',*plugins,'-passes=ebpfos-check-scope<'+name+'>,'+passes,bound,'-o',target])
        after=bodies(dis(target));changed={f for f in before if before[f]!=after[f]}
        expected={name}if name not in ('','source_guard')else set()
        assert changed==expected,(label,changed,expected)
        rows.append(dict(scope='compiler',case=label,verdict='pass',changed_bodies=len(changed)))
        again=a.work/(label+'-again.bc')
        run(label+'-again',['opt-18',*plugins,'-passes='+passes,target,'-o',again])
        assert bodies(dis(again))==after,label+' not idempotent'
        rows.append(dict(scope='compiler',case=label+'-idempotent',verdict='pass',changed_bodies=0))
    refused=run('missing-body',['opt-18',*plugins,'-passes=ebpfos-check-scope<absent>,verify',bound,'-o',a.work/'absent.bc'],False)
    assert refused.returncode and b'defined changed function'in refused.stderr
    rows.append(dict(scope='compiler',case='missing-body',verdict='refused',changed_bodies=0))
    if a.image:
        if not a.loader:p.error('--image needs --loader')
        c=a.work/'guest.c';c.write_text(GUEST_SOURCE);unit=a.work/'guest.bc'
        run('guest-source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',c,'-o',unit])
        run('guest-bind',['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),
                         '-passes=ebpfos-koperation-bindings,verify',unit,'-o',unit])
        files={'loader':a.loader.resolve()};launch=''
        for mode in ['direct','checked']:
            output=a.work/(mode+'-guest.bc');obj=output.with_suffix('.o')
            scope='changed_read'if mode=='checked'else ''
            run(mode+'-guest',['opt-18',*plugins,'-passes=ebpfos-check-scope<'+scope+'>,ebpfos-checked-null-uses,verify',unit,'-o',output])
            run(mode+'-opt',['opt-18','-passes=default<O2>,verify',output,'-o',output])
            run(mode+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj])
            files[mode+'.o']=obj
            option=' --expect-terminal-refusal'if a.expect_terminal_refusal else ''
            launch+='/loader /'+mode+'.o'+option+' > /output/'+mode+'.stdout 2> /output/'+mode+'.stderr\necho $? > /output/'+mode+'.rc\n'
        sys.path.insert(0,str(ROOT));from runtime.link.pipeline import guest
        guest(a.work/'kvm',a.out/'kvm',a.image.resolve(),files,launch,'checks',
              memory_mib=2048,timeout_seconds=180,retire_staging=True)
        logs=a.out/'kvm/checks'
        def output(name):return gzip.decompress((logs/name).read_bytes()).decode()
        assert output('direct.rc.gz').strip()=='1'
        assert "invalid mem access 'map_value_or_null'"in output('direct.stderr.gz')
        assert output('checked.rc.gz').strip()=='0',output('checked.stdout.gz')
        if a.expect_terminal_refusal:
            assert 'run,0,-1,1,0'in output('checked.stdout.gz')
            assert 'run,1,-1,1,0'in output('checked.stdout.gz')
            controls=[('checked-load','admitted'),('terminal-empty-map-run','refused'),('terminal-present-map-run','refused')]
        else:
            assert 'run,0,0,0,4294967282'in output('checked.stdout.gz')
            assert 'run,1,0,0,37'in output('checked.stdout.gz')
            controls=[('checked-null-fault','pass'),('checked-valid-read','pass')]
        for case,verdict in [('direct-unproved-read','refused'),*controls]:
            rows.append(dict(scope='KVM',case=case,verdict=verdict,changed_bodies=''))
    with(a.out/'checks.csv').open('w')as f:
        writer=csv.DictWriter(f,fieldnames=['scope','case','verdict','changed_bodies'],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(checks=len(rows),kvm=bool(a.image))))


if __name__=='__main__':main()
