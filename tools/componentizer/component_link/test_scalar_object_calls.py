#!/usr/bin/env python3
"""Build bounded-byte calls and rejected NULL/short/native-object calls."""
import argparse,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--null-slot',action='store_true');p.add_argument('--memory-intrinsic',action='store_true');p.add_argument('--typedef-record',action='store_true');p.add_argument('--numeric-read',action='store_true');p.add_argument('--record-copy',action='store_true');p.add_argument('--incoming-bits',action='store_true');p.add_argument('--address-plugin',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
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
if a.record_copy:
 source=source.replace('struct task_struct {unsigned value;};','struct task_struct {struct task_struct *next;unsigned value;};')
 source=source.replace('word required(struct task_struct *p T Q,word x) {p->value=(unsigned)x;return x;}','word required(struct task_struct *p T Q,const struct task_struct *src T Q,word x) {if(src)__builtin_memcpy(p,src,sizeof(*p));else __builtin_memset(p,0,sizeof(*p));return x;}')
 source=source.replace('struct task_struct *p=(void *)io.bytes;','struct task_struct *p=(void *)io.bytes;const struct task_struct *src=(void *)(io.bytes+32);')
 source=source.replace('#endif','#elif MODE == 5\n if(x&1)src=0;\n#elif MODE == 6\n src=(void *)((char *)&io+sizeof(io)-1);\n#elif MODE == 7\n src=current_task();\n#endif')
 source=source.replace('io.present=required(p,x);','io.present=required(p,src,x);')
if a.incoming_bits:
 assert a.address_plugin
 source=source.replace('struct task_struct {unsigned value;};','struct task_struct {struct task_struct *next;unsigned value;};')
 source=source.replace('word required(struct task_struct *p T Q,word x) {p->value=(unsigned)x;return x;}','word required(struct task_struct *p T Q,struct task_struct *src T Q,word x) {p->next=src;return x;}')
 source=source.replace('io.present=required(p,x);','io.present=required(p,(void *)x,x);')
if a.typedef_record:source=source.replace('static void *(*current_task)', 'typedef struct task_struct task_alias;\nstatic void *(*current_task)').replace('struct task_struct *p','task_alias *p')
(a.out/'source.c').write_text(source)
for mode in range(8 if a.record_copy else 5):
 d=a.out/str(mode);d.mkdir(exist_ok=True)
 run(str(mode)+'-compile',['clang-18','-O1','-g','-target','bpf','-fno-delete-null-pointer-checks','-fno-discard-value-names','-DMODE='+str(mode),'-S','-emit-llvm',a.out/'source.c','-o',d/'source.ll'])
 s=(d/'source.ll').read_text();s,n=re.subn(r'(^define[^\n]*@required\(ptr)',r'\1 "ebpfos.typed.object"',s,flags=re.M);assert n==1
 if a.record_copy or a.incoming_bits:
  s,n=re.subn(r'(^define[^\n]*@required\([^\n]*?)(ptr)([^,\n]*%src\b)',r'\1\2 "ebpfos.typed.object" "ebpfos.inferred.read.object"\3',s,flags=re.M);assert n==1
 (d/'profile.ll').write_text(s)
 result=json.loads(run(str(mode)+'-contracts',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-scalar-object-writers,verify',d/'profile.ll','-o',d/'after.bc']));assert result['scalar_object_writers']==1 and result.get('record_representation_readers',0)==int(a.record_copy),result
 if a.incoming_bits:
  run(str(mode)+'-transport',['opt-18','-load-pass-plugin='+str(a.address_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',d/'after.bc','-o',d/'transport.bc'])
 run(str(mode)+'-unchanged',['llvm-diff-18',d/'profile.ll',d/'after.bc'])
 for arm,src in [('before',d/'profile.ll'),('after',d/('transport.bc'if a.incoming_bits else'after.bc'))]:run(str(mode)+'-'+arm,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',src,'-o',d/(arm+'.o')])
print(json.dumps(dict(caller_controls=8 if a.record_copy else 5,source_bodies_unchanged=16 if a.record_copy else 10,kvm=False)))
