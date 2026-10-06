#!/usr/bin/env python3
"""Exercise native-field recovery and scalar/container/ABI exclusions through LLVM APIs."""
import argparse,json,os,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/componentizer'))
from test_btf_globals import run
from test_btf_native_storage import SOURCE
from test_elf_types import sections
EXTRA=r'''
struct other { unsigned long value; };
struct otherbank { struct other *p; };
#ifdef NATIVE_BTF
void *bpf_rdonly_cast(const void *obj__ign,unsigned int btf_id__k) { return (void *)obj__ign; }
#endif
struct child *field(struct bank *p) { return p->p; }
struct child *follow(struct bank *p) { struct child *q=p->p; return q ? q->next : q; }
unsigned long chain(struct bank *p) { return p->p->next->value; }
unsigned long guarded(struct bank *p) { struct child *q=p->p; return q ? q->value : 123; }
unsigned long volatile_field(struct bank *p) { return *(volatile unsigned long *)&p->p->value; }
unsigned long direct_global(void) { return native_single.p->value; }
unsigned long merge_select(struct bank *p,struct bank *r,int n) {
 struct child *a=*(struct child *volatile *)&p->p,*b=*(struct child *volatile *)&r->p;
 struct child *q=n?a:b;return q ? q->value : 123;
}
unsigned long merge_phi(struct bank *p,struct bank *r,int n) {
 struct child *q;if(n)q=*(struct child *volatile *)&p->p;else q=*(struct child *volatile *)&r->p;
 return q ? q->value : 123;
}
unsigned long merge_integer(struct bank *p,struct bank *r,int n) {
 unsigned long a=(unsigned long)*(struct child *volatile *)&p->p,b=(unsigned long)*(struct child *volatile *)&r->p;
 unsigned long q=n?a:b;return q ? *(unsigned long *)q : 123;
}
unsigned long merge_chain(struct bank *p,struct bank *r,int n) {
 struct child *a=*(struct child *volatile *)&p->p,*b=*(struct child *volatile *)&r->p;
 struct child *q=n?a:b;return q->next->value;
}
unsigned long merge_unknown(struct bank *p,unsigned long unknown,int n) {
 struct child *a=*(struct child *volatile *)&p->p,*q=n?a:(struct child *)unknown;return q->value;
}
unsigned long merge_null(struct bank *p,int n) {
 struct child *a=*(struct child *volatile *)&p->p,*q=n?a:0;return q ? q->value : 123;
}
unsigned long merge_conflict(struct bank *p,struct otherbank *r,int n) {
 struct child *a=*(struct child *volatile *)&p->p;
 struct other *b=*(struct other *volatile *)&r->p;
 return *(unsigned long *)(n?(void *)a:(void *)b);
}
unsigned long merge_offset(struct bank *p,struct bank *r,int n) {
 struct child *a=*(struct child *volatile *)&p->p,*b=*(struct child *volatile *)&r->p;
 struct child *q=n?a+1:b+1;return q->value;
}
unsigned long merge_loop(struct bank *p,unsigned int n) {
 struct child *q=p->p;while(n--)q=q->next;return q->value;
}
unsigned long bad_parent(struct bank *p) { return *(unsigned long *)((char *)p->p-8); }
struct child *scalar(struct bank *p) { return (struct child *)(unsigned long)p->length; }
struct child *variable(struct bank *p,unsigned int n) { return *(struct child **)((char *)p+n); }
struct child *parent(struct child *p) { return *(struct child **)((char *)p-8); }
#ifndef NATIVE_BTF
struct child *atomic(struct bank *p) { return __atomic_load_n(&p->p,__ATOMIC_ACQUIRE); }
#endif
'''
DIFFERENTIAL=r'''
void *bpf_rdonly_cast(const void *p,unsigned int id) { (void)id;return (void *)p; }
unsigned long a_merge_select(struct bank *,struct bank *,int);
unsigned long b_merge_select(struct bank *,struct bank *,int);
unsigned long a_merge_phi(struct bank *,struct bank *,int);
unsigned long b_merge_phi(struct bank *,struct bank *,int);
unsigned long a_merge_integer(struct bank *,struct bank *,int);
unsigned long b_merge_integer(struct bank *,struct bank *,int);
unsigned long a_merge_chain(struct bank *,struct bank *,int);
unsigned long b_merge_chain(struct bank *,struct bank *,int);
int main(void) {
 struct child nodes[4]={{0,0},{0,0},{0,0},{0,0}};
 struct bank p={0},q={0};p.p=&nodes[0];q.p=&nodes[1];
 nodes[0].next=&nodes[2];nodes[1].next=&nodes[3];
 unsigned long state=17;
 for(int i=0;i<2000;++i) {
  state=state*6364136223846793005UL+1;
  for(int j=0;j<4;++j)nodes[j].value=state+(unsigned long)j*931;
  int n=(int)(state>>32)&1;unsigned long want=n?nodes[0].value:nodes[1].value;
  if(a_merge_select(&p,&q,n)!=want || b_merge_select(&p,&q,n)!=want ||
     a_merge_phi(&p,&q,n)!=want || b_merge_phi(&p,&q,n)!=want ||
     a_merge_integer(&p,&q,n)!=want || b_merge_integer(&p,&q,n)!=want ||
     a_merge_chain(&p,&q,n)!=(n?nodes[2].value:nodes[3].value) ||
     b_merge_chain(&p,&q,n)!=(n?nodes[2].value:nodes[3].value))return 1;
 }
 p.p=0;
 if(a_merge_select(&p,&q,1)!=123 || b_merge_select(&p,&q,1)!=123 ||
    a_merge_phi(&p,&q,1)!=123 || b_merge_phi(&p,&q,1)!=123 ||
    a_merge_integer(&p,&q,1)!=123 || b_merge_integer(&p,&q,1)!=123)return 2;
 return 0;
}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='pointer-reads-',dir=a.plugin.resolve().parent) as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE+EXTRA)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  flags=run('llvm-config','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter').stdout.split();lib=ROOT/'.build/libbpf-syscall-probe/build'
  for target,source in [('prepare',ROOT/'tools/componentizer/test_btf_native_storage.cpp'),('inspect',ROOT/'experiments/v-verifier/test_native_pointer_reads.cpp'),('mutate',ROOT/'experiments/v-verifier/test_btf_storage_reads.cpp')]:
   run('clang++','-O1',source,'-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/target,*flags)
  for mode in ['fastcall','parameter-tag','unknown-tag','missing-helper','wrong-helper']:
   run(w/'mutate','--mutate',w/'native.o',w/(mode+'.btf'),mode)
  cases=[('precise',[],'precise','native.o',12),('missing',[],'missing','native.o',11),('wrong_source',['-DWRONG_SOURCE'],'precise','native.o',0)]
  cases += [(mode,[],'precise',mode+'.btf',12 if mode=='fastcall' else 0) for mode in ['fastcall','parameter-tag','unknown-tag','missing-helper','wrong-helper']]
  for name,defines,mode,btf,expected in cases:
   run('clang','-O1','-g','-emit-llvm',*defines,'-c',w/'fixture.c','-o',w/'frontend.bc')
   run(w/'prepare','--prepare',w/'frontend.bc',w/'source.bc',mode)
   env={**os.environ,'EBPFOS_TYPE_BTF':str(w/btf)};plugin='-load-pass-plugin='+str(a.plugin.resolve())
   report=json.loads(run('opt',plugin,'-passes=ebpfos-btf-native-pointer-reads,verify',w/'source.bc','-o',w/'typed.bc',env=env).stdout)
   assert report['native_pointer_reads']==expected,(name,report)
   run(w/'inspect',w/'typed.bc',w/'native.o',str(expected))
   if name=='precise':
    run(w/'inspect',w/'source.bc','--null-join',w/'null-join.bc')
    null=json.loads(run('opt',plugin,'-passes=ebpfos-btf-native-pointer-reads,verify',w/'null-join.bc','-o',w/'null-typed.bc',env=env).stdout)
    assert null['native_pointer_reads']==expected-1,null
    run(w/'inspect',w/'null-typed.bc',w/'native.o',str(expected-1))
    for variant,prefix in [('source','a_'),('typed','b_')]:
     run(w/'inspect',w/(variant+'.bc'),'--native',prefix,w/(variant+'-native.bc'))
     run('llc','-mtriple=x86_64','-filetype=obj',w/(variant+'-native.bc'),'-o',w/(variant+'-native.o'))
    (w/'differential.c').write_text('#define NATIVE_BTF\n'+SOURCE+DIFFERENTIAL)
    run('clang',w/'differential.c',w/'source-native.o',w/'typed-native.o','-no-pie','-o',w/'differential')
    run(w/'differential');print('2000 native join differentials and original null guards PASS; host diagnostic only',flush=True)
   second=json.loads(run('opt',plugin,'-passes=ebpfos-btf-native-pointer-reads,verify',w/'typed.bc','-o',w/'twice.bc',env=env).stdout)
   assert second['native_pointer_reads']==0,(name,second)
   for variant in ['source','typed','twice']:
    run(w/'inspect',w/(variant+'.bc'),'--codegen',w/(variant+'-codegen.bc'))
    run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(variant+'-codegen.bc'),'-o',w/(variant+'.o'))
   before=sections((w/'source.o').read_bytes())[1];after=sections((w/'typed.o').read_bytes())[1];twice=sections((w/'twice.o').read_bytes())[1]
   assert all(data==twice[n][1] for n,(header,data) in after.items() if header[2]&4),name
   if expected==0:assert all(data==after[n][1] for n,(header,data) in before.items() if header[2]&4),name
   print(name,'PASS',report,flush=True)
if __name__=='__main__':main()
