#!/usr/bin/env python3
"""Test optional LLVM native-storage reads, allocation exclusions and exact addresses."""
import argparse,json,os,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools/componentizer"))
from test_btf_globals import run
from test_btf_native_storage import SOURCE
from test_elf_types import sections
EXTRA=r'''
#ifdef NATIVE_BTF
void *bpf_rdonly_cast(const void *obj__ign,unsigned int btf_id__k) { return (void *)obj__ign; }
#else
struct child *load_unknown(struct bank *p) { return p->p; }
struct child *load_variable(unsigned int n) { return native_records[n].p; }
struct child *load_atomic(void) { return __atomic_load_n(&native_single.p,__ATOMIC_ACQUIRE); }
struct child *load_volatile(void) { return *(struct child *volatile *)&native_single.p; }
void store_field(struct child *p) { native_single.p=p; }
#endif
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='btf-storage-reads-',dir=ROOT/'.build/v-btf-storage-reads') as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE+EXTRA)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o');native=(w/'native.o').read_bytes()
  flags=run('llvm-config','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter').stdout.split();lib=ROOT/'.build/libbpf-syscall-probe/build'
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_btf_storage_reads.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  for mode in ['fastcall','parameter-tag','unknown-tag','extern','extent','percpu','duplicate-allocation','missing-helper','wrong-helper']:
   run(w/'inspect','--mutate',w/'native.o',w/(mode+'.btf'),mode)
  cases=[('precise',[],'precise','native.o',5),('integer_expression',[],'integer-expression','native.o',5),
   ('forward',['-DFORWARD_CHILD'],'precise','native.o',5),('wrong_source',['-DWRONG_SOURCE'],'precise','native.o',0),
   ('missing',[],'missing','native.o',0),('expression',[],'expression','native.o',0),
   ('wrong_ir',[],'wrong-ir','native.o',0),('wrong_bound',[],'wrong-bound','native.o',2)]
  cases += [(mode,[],'precise',mode+'.btf',5 if mode=='fastcall' else 2 if mode in ['extern','extent','duplicate-allocation'] else 0)
            for mode in ['fastcall','parameter-tag','unknown-tag','extern','extent','percpu','duplicate-allocation','missing-helper','wrong-helper']]
  for case,defines,mode,btf,expected in cases:
   # The storage-layout mutation fixture predates these instruction GEPs.
   # Keep its original constant-expression-only module verifier-valid.
   (w/'fixture.c').write_text(SOURCE if mode=='wrong-ir' else SOURCE+EXTRA)
   run('clang','-O1','-g','-emit-llvm',*defines,'-c',w/'fixture.c','-o',w/'frontend.bc');run(w/'inspect','--prepare',w/'frontend.bc',w/'source.bc',mode)
   env={**os.environ,'EBPFOS_TYPE_BTF':str(w/btf)};plugin='-load-pass-plugin='+str(a.plugin.resolve())
   report=json.loads(run('opt',plugin,'-passes=ebpfos-btf-native-storage-reads,verify',w/'source.bc','-o',w/'reads.bc',env=env).stdout)
   assert report['native_storage_reads']==expected,(case,report)
   run(w/'inspect','--check-reads',w/'source.bc',w/'reads.bc',w/btf,str(expected))
   second=json.loads(run('opt',plugin,'-passes=ebpfos-btf-native-storage-reads,verify',w/'reads.bc','-o',w/'twice.bc',env=env).stdout)
   assert second['native_storage_reads']==0,(case,second)
   for variant in ['source','reads','twice']:
    run(w/'inspect','--codegen-fixture',w/(variant+'.bc'),w/(variant+'-codegen.bc'))
    run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(variant+'-codegen.bc'),'-o',w/(variant+'.o'))
   before=sections((w/'source.o').read_bytes())[1];after=sections((w/'reads.o').read_bytes())[1];twice=sections((w/'twice.o').read_bytes())[1]
   assert all(data==twice[n][1] for n,(header,data) in after.items() if header[2]&4),case
   if expected==0:assert all(data==after[n][1] for n,(header,data) in before.items() if header[2]&4),case
   assert (w/'native.o').read_bytes()==native
   print(case,'PASS',report,flush=True)
if __name__=='__main__':main()
