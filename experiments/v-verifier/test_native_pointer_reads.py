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
#ifdef NATIVE_BTF
void *bpf_rdonly_cast(const void *obj__ign,unsigned int btf_id__k) { return (void *)obj__ign; }
#endif
struct child *field(struct bank *p) { return p->p; }
struct child *follow(struct bank *p) { struct child *q=p->p; return q ? q->next : q; }
unsigned long chain(struct bank *p) { return p->p->next->value; }
unsigned long guarded(struct bank *p) { struct child *q=p->p; return q ? q->value : 123; }
unsigned long volatile_field(struct bank *p) { return *(volatile unsigned long *)&p->p->value; }
unsigned long direct_global(void) { return native_single.p->value; }
unsigned long bad_parent(struct bank *p) { return *(unsigned long *)((char *)p->p-8); }
struct child *scalar(struct bank *p) { return (struct child *)(unsigned long)p->length; }
struct child *variable(struct bank *p,unsigned int n) { return *(struct child **)((char *)p+n); }
struct child *parent(struct child *p) { return *(struct child **)((char *)p-8); }
#ifndef NATIVE_BTF
struct child *atomic(struct bank *p) { return __atomic_load_n(&p->p,__ATOMIC_ACQUIRE); }
#endif
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='pointer-reads-',dir=ROOT/'.build/v-btf-pointer-reads') as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE+EXTRA)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  flags=run('llvm-config','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter').stdout.split();lib=ROOT/'.build/libbpf-syscall-probe/build'
  for target,source in [('prepare',ROOT/'tools/componentizer/test_btf_native_storage.cpp'),('inspect',ROOT/'experiments/v-verifier/test_native_pointer_reads.cpp'),('mutate',ROOT/'experiments/v-verifier/test_btf_storage_reads.cpp')]:
   run('clang++','-O1',source,'-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/target,*flags)
  for mode in ['fastcall','parameter-tag','unknown-tag','missing-helper','wrong-helper']:
   run(w/'mutate','--mutate',w/'native.o',w/(mode+'.btf'),mode)
  cases=[('precise',[],'precise','native.o',6),('missing',[],'missing','native.o',5),('wrong_source',['-DWRONG_SOURCE'],'precise','native.o',0)]
  cases += [(mode,[],'precise',mode+'.btf',6 if mode=='fastcall' else 0) for mode in ['fastcall','parameter-tag','unknown-tag','missing-helper','wrong-helper']]
  for name,defines,mode,btf,expected in cases:
   run('clang','-O1','-g','-emit-llvm',*defines,'-c',w/'fixture.c','-o',w/'frontend.bc')
   run(w/'prepare','--prepare',w/'frontend.bc',w/'source.bc',mode)
   env={**os.environ,'EBPFOS_TYPE_BTF':str(w/btf)};plugin='-load-pass-plugin='+str(a.plugin.resolve())
   report=json.loads(run('opt',plugin,'-passes=ebpfos-btf-native-pointer-reads,verify',w/'source.bc','-o',w/'typed.bc',env=env).stdout)
   assert report['native_pointer_reads']==expected,(name,report)
   run(w/'inspect',w/'typed.bc',w/'native.o',str(expected))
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
