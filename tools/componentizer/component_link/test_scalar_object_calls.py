#!/usr/bin/env python3
"""Build bounded-byte calls and rejected NULL/short/native-object calls."""
import argparse,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--null-slot',action='store_true');p.add_argument('--memory-intrinsic',action='store_true');p.add_argument('--typedef-record',action='store_true');p.add_argument('--numeric-read',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
def run(label,args):
 q=subprocess.run(list(map(str,args)),capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=list(map(str,args)),rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert not q.returncode,(label,q.stderr);return q.stdout
# The small source object is a byte view, not the native task layout. The last
# deliberately incompatible caller uses the real stock task producer; it must
# reject at the byte-memory interface and is never executed.
source='''typedef unsigned long word;
struct task_struct {unsigned value;};
static void *(*current_task)(void)=(void *)158;
__attribute__((section(".bss.wkio"))) struct {word input;unsigned char bytes[64];word present;} io;
#define T __attribute__((btf_decl_tag("arg:trusted")))
#define Q __attribute__((btf_decl_tag("arg:nullable")))
__attribute__((noinline)) word required(struct task_struct *p T Q,word x) {p->value=(unsigned)x;return x;}
__attribute__((section("syscall"),used)) int packet(void *ctx) {
 word x=io.input;struct task_struct *p=(void *)io.bytes;
#if MODE == 1
 p=0;
#elif MODE == 2
 if(x&1)p=0;
#elif MODE == 3
 p=(void *)((char *)&io+sizeof(io)-1);
#elif MODE == 4
 p=current_task();
#endif
 io.present=required(p,x);return 0;
}
__attribute__((section("license"),used)) char fixture_license[]="GPL";
'''
if a.null_slot:source=source.replace('struct task_struct {unsigned value;};','struct task_struct {struct task_struct *next;unsigned value;};').replace('p->value=(unsigned)x;','p->next=0;')
if a.memory_intrinsic:source=source.replace('struct task_struct {unsigned value;};','struct task_struct {unsigned char bytes[32];};').replace('p->value=(unsigned)x;','__builtin_memset(p,0,sizeof(*p));')
if a.numeric_read:source=source.replace('struct task_struct {unsigned value;};','struct task_struct {struct task_struct *next;unsigned value;};').replace('p->value=(unsigned)x;return x;','word observed=p->next!=0;p->value=(unsigned)x;return x+observed;')
if a.typedef_record:source=source.replace('static void *(*current_task)', 'typedef struct task_struct task_alias;\nstatic void *(*current_task)').replace('struct task_struct *p','task_alias *p')
(a.out/'source.c').write_text(source)
for mode in range(5):
 d=a.out/str(mode);d.mkdir(exist_ok=True)
 run(str(mode)+'-compile',['clang-18','-O1','-g','-target','bpf','-fno-delete-null-pointer-checks','-fno-discard-value-names','-DMODE='+str(mode),'-S','-emit-llvm',a.out/'source.c','-o',d/'source.ll'])
 s=(d/'source.ll').read_text();s,n=re.subn(r'(^define[^\n]*@required\(ptr)',r'\1 "ebpfos.typed.object"',s,flags=re.M);assert n==1
 (d/'profile.ll').write_text(s)
 result=json.loads(run(str(mode)+'-contracts',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-scalar-object-writers,verify',d/'profile.ll','-o',d/'after.bc']));assert result['scalar_object_writers']==1,result
 run(str(mode)+'-unchanged',['llvm-diff-18',d/'profile.ll',d/'after.bc'])
 for arm,src in [('before',d/'profile.ll'),('after',d/'after.bc')]:run(str(mode)+'-'+arm,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',src,'-o',d/(arm+'.o')])
print(json.dumps(dict(caller_controls=5,source_bodies_unchanged=10,kvm=False)))
