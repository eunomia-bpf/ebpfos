"""Iterator-derived affine counters preserve source exits and memory effects.

Arguments: before composition driver, after composition driver, output directory.
The drivers use component_link/test_composed_finite_state_loops.cpp.
"""

from pathlib import Path

import json

import re

import subprocess

import sys

commands = []

def run(label, command):
    command = list(map(str, command))
    result = subprocess.run(command, capture_output=True, text=True)
    (out/(label+'.log')).write_text(result.stdout+result.stderr)
    commands.append(dict(label=label, command=command, rc=result.returncode))
    (out/'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()
    return result.stdout+result.stderr

source = '''
typedef unsigned long word;
#define N __attribute__((noinline))
N word stack_source(const volatile unsigned char *p) {
 volatile unsigned slots[4]={0};word sum=0;for(word i=0;i<16;i++){slots[i&3]+=p[i];sum+=slots[i&3];}return sum;
}
N word four(const volatile unsigned char *p, unsigned stop) {
 word sum=0;for(word i=0;i<4;i++){unsigned v=p[i];if(v==stop)break;sum+=v;}return sum;
}
N word sixteen(const volatile unsigned char *p) {
 word sum=0;for(word i=0;i<16;i++)sum+=p[i];return sum;
}
N word descending(const volatile unsigned char *p) {
 word sum=0;for(word i=16;i;i--)sum+=p[i-1];return sum;
}
N word stride(const volatile unsigned char *p) {
 word sum=0;for(word i=3;i<19;i+=3)sum+=p[i];return sum;
}
N word wrapping(const volatile unsigned char *p) {
 word sum=0;for(word i=~3UL;i!=3;i++)sum+=p[(unsigned char)i];return sum;
}
N word narrow_nonzero(const volatile unsigned char *p) {
 unsigned char count=0;for(word i=0;i<7;i++)if(p[i])count++;return count;
}
N word count_nonzero(const volatile unsigned char *p) {
 word count=0;for(word i=0;i<7;i++)if(p[i])count++;return count;
}
N word hundred(volatile unsigned char *p) {
 word sum=0;for(word i=0;i<100;i++){p[i]^=i*7;sum+=p[i];}return sum;
}
N word writer(volatile unsigned char *p) {
 word sum=0;for(word i=0;i<16;i++){p[i]^=i*13;sum+=p[i];}return sum;
}
'''

rows = []

outputs=[]


def main():
    global after, arm, before, body, branch, inputs, ir, line, log, match, name, new, new_object, next_line, next_object, next_value, out, replacement, represented, text, tool, variants
    before, after, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    (out/'source.c').write_text(source)
    run('source', ['clang-18','-target','bpf','-O1','-g','-fno-unroll-loops',
                   '-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    for arm, tool in [('before',before),('after',after)]:
        log = run(arm, [tool,out/'source.bc',out/(arm+'.bc')])
        for name in ['four','sixteen','descending','stride','wrapping','hundred','count_nonzero','narrow_nonzero','writer']:
            represented = 'numeric_iterator_induction '+name+' ' in log
            assert represented == (arm=='after'), (arm,name,log)
            rows.append(dict(case=name,arm=arm,represented=represented,passed=True))
        if arm=='after': assert 'source_carried_range narrow_nonzero width=8' in log
        assert 'numeric_iterator_induction stack_source ' not in log
        rows.append(dict(case='stack_source',arm=arm,represented=False,passed=True))
    run('repeat', [after,out/'after.bc',out/'twice.bc'])
    run('idempotent', ['llvm-diff-18',out/'after.bc',out/'twice.bc'])
    text = run('before-ir', ['llvm-dis-18',out/'before.bc','-o','-'])
    match = re.search(r'^define[^\n]*@sixteen\([^\n]*\{\n.*?^}',text,re.M|re.S)
    assert match
    body = match[0]
    new = next(line for line in body.splitlines() if 'call i32 @bpf_iter_num_new' in line)
    next_line = next(line for line in body.splitlines() if 'call ptr @bpf_iter_num_next' in line)
    new_object = re.search(r'@bpf_iter_num_new\(ptr ([^,]+),',new)[1]
    next_object = re.search(r'@bpf_iter_num_next\(ptr ([^)]+)\)',next_line)[1]
    branch = next(line for line in body.splitlines() if 'br i1' in line and '%loop.resume' in line)
    next_value = re.search(r'(%[^ ]+) = call ptr',next_line)[1]
    variants = {
        'nonzero_start': body.replace(new,new.replace('i32 0,','i32 1,')),
        'reinitialized': body.replace(new,new+'\n  %again = call i32 @bpf_iter_num_new(ptr '+new_object+', i32 0, i32 16)'),
        'advanced_before_loop': body.replace(new,new+'\n  %earlier = call ptr @bpf_iter_num_next(ptr '+new_object+')'),
        'two_advances_per_iteration': body.replace(next_line,next_line+'\n  %second = call ptr @bpf_iter_num_next(ptr '+next_object+')'),
        'unguarded_next': body.replace(branch,re.sub(r'br i1 %[^,]+,','br i1 true,',branch)),
        'next_value_write': body.replace(next_line,next_line+'\n  store i32 9, ptr '+next_value+', align 4'),
        'next_value_escape': body.replace(next_line,next_line+'\n  call void @escape(ptr '+next_value+')'),
        'opaque_storage_read': body.replace(new,new+'\n  %opaque = load volatile i64, ptr '+new_object+', align 8'),
    }
    for name, replacement in variants.items():
        ir = text.replace(body,replacement)
        if name=='next_value_escape': ir += '\ndeclare void @escape(ptr)\n'
        (out/(name+'.ll')).write_text(ir)
        log = run(name,[after,out/(name+'.ll'),out/(name+'.bc')])
        assert 'numeric_iterator_induction sixteen ' not in log,(name,log)
        rows.append(dict(case=name,arm='after',represented=False,passed=True))
    (out/'host.c').write_text('''
#include <stdio.h>
#include <stdint.h>
#include <string.h>
extern unsigned long four(const volatile unsigned char *,unsigned);
extern unsigned long sixteen(const volatile unsigned char *);
extern unsigned long descending(const volatile unsigned char *);
extern unsigned long stride(const volatile unsigned char *);
extern unsigned long writer(volatile unsigned char *);
extern unsigned long wrapping(const volatile unsigned char *);
extern unsigned long hundred(volatile unsigned char *);
extern unsigned long count_nonzero(const volatile unsigned char *);
extern unsigned long stack_source(const volatile unsigned char *);
struct iterator {int current,end;};
int bpf_iter_num_new(struct iterator *p,int start,int end){p->current=start-1;p->end=end;return 0;}
int *bpf_iter_num_next(struct iterator *p){if(p->current+1>=p->end)return 0;p->current++;return &p->current;}
void bpf_iter_num_destroy(struct iterator *p){p->current=p->end=0;}
int main(void){uint64_t random=1;for(unsigned n=0;n<4096;n++){
 unsigned char p[256];for(unsigned i=0;i<256;i++){random^=random<<13;random^=random>>7;random^=random<<17;p[i]=random;}
 unsigned long a=four(p,n&255),b=sixteen(p),c=descending(p),d=stride(p),e=writer(p),f=wrapping(p),g=hundred(p),h=count_nonzero(p),j=stack_source(p);
 printf("%lu:%lu:%lu:%lu:%lu:%lu:%lu:%lu:%lu:",a,b,c,d,e,f,g,h,j);for(unsigned i=0;i<256;i++)printf("%02x",p[i]);puts("");
}}
''')
    run('host-subset',['llvm-extract-18','--delete','--func=narrow_nonzero',out/'after.bc','-o',out/'after-host.bc'])
    for arm, inputs in [('original',[out/'source.c']),('after',[out/'after-host.bc'])]:
        run(arm+'-host-build',['clang-18','-O1','-fno-unroll-loops','-Wno-override-module',
                              '-target','x86_64-linux-gnu',*inputs,out/'host.c','-o',out/(arm+'.host')])
        outputs.append(run(arm+'-host-run',[out/(arm+'.host')]))
    assert outputs[0]==outputs[1]
    (out/'summary.json').write_text(json.dumps(dict(controls=rows,idempotent=True,
        host_function_pairs=36864,host_object_bytes=256,host_outputs_equal=True),indent=2))
    print(len(rows),'controls and 36,864 host function pairs passed')
