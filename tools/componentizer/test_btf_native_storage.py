#!/usr/bin/env python3
"""Check native aggregate roots and constant-expression pointer field accesses."""
import argparse,json,os,tempfile
from pathlib import Path
from test_btf_globals import ROOT,run
from test_elf_types import sections
SOURCE=r'''
#ifdef FORWARD_CHILD
struct child;
#else
struct child { unsigned long value; struct child *next; };
#endif
union choice { unsigned long bits; struct child *p; };
struct bank {
#ifdef WRONG_SOURCE
struct child *p; int length;
#else
int length; struct child *p;
#endif
union choice choice;
};
struct bank native_records[2];
struct bank native_single;
struct bank component_records[2];
#ifdef NATIVE_BTF
struct child native_child;
#endif
#ifndef NATIVE_BTF
struct child *load_record(void) { return native_records[1].p; }
struct child *load_single(void) { return native_single.p; }
unsigned long load_bits(void) { return (unsigned long)native_records[1].p; }
unsigned int load_truncated(void) { return (unsigned long)native_records[1].p; }
struct child *load_union(void) { return native_records[1].choice.p; }
struct child *load_negative(void) { return *(struct child **)((char *)native_records-8); }
struct child *load_component(void) { return component_records[1].p; }
#endif
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--control-plugin',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='btf-native-storage-') as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o');native_bytes=(w/'native.o').read_bytes()
  flags=run('llvm-config','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter').stdout.split();lib=ROOT/'.build/libbpf-syscall-probe/build'
  run('clang++','-O1',ROOT/'tools/componentizer/test_btf_native_storage.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  run(w/'inspect','--duplicate',w/'native.o',w/'ambiguous.btf')
  for case,defines,mode,btf,roots,expected in [
   ('precise',[],'precise','native.o',2,'records'),
   ('forward',['-DFORWARD_CHILD'],'precise','native.o',2,'records'),
   ('integer_expression',[],'integer-expression','native.o',2,'records'),
   ('missing',[],'missing','native.o',0,'none'),
   ('expression',[],'expression','native.o',0,'none'),
   ('wrong_source',['-DWRONG_SOURCE'],'precise','native.o',0,'none'),
   ('wrong_ir',[],'wrong-ir','native.o',0,'none'),
   ('wrong_bound',[],'wrong-bound','native.o',1,'single'),
   ('ambiguous',[],'precise','ambiguous.btf',1,'single')]:
   run('clang','-O1','-g','-emit-llvm',*defines,'-c',w/'fixture.c','-o',w/'frontend.bc');run(w/'inspect','--prepare',w/'frontend.bc',w/'source.bc',mode)
   env={**os.environ,'EBPFOS_TYPE_BTF':str(w/btf)};plugin='-load-pass-plugin='+str(a.plugin.resolve())
   report=json.loads(run('opt',plugin,'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'typed.bc',env=env).stdout)
   assert report['global_storage_roots']==roots,(case,report);run(w/'inspect','--check',w/'typed.bc',w/'native.o',expected)
   second=json.loads(run('opt',plugin,'-passes=ebpfos-btf-types,verify',w/'typed.bc','-o',w/'twice.bc',env=env).stdout);assert report==second,(case,report,second)
   for variant in ['source','typed','twice']:run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(variant+'.bc'),'-o',w/(variant+'.o'))
   before=sections((w/'source.o').read_bytes())[1];after=sections((w/'typed.o').read_bytes())[1];twice=sections((w/'twice.o').read_bytes())[1]
   assert before['.BTF'][1]==after['.BTF'][1]==twice['.BTF'][1],case
   assert all(data==after[n][1]==twice[n][1] for n,(header,data) in before.items() if header[2]&4),case
   if case=='precise' and a.control_plugin:
    control=json.loads(run('opt','-load-pass-plugin='+str(a.control_plugin.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'control.bc',env=env).stdout)
    assert control['field_accesses']==0,control
   assert (w/'native.o').read_bytes()==native_bytes
   print(case,'PASS',report,flush=True)
if __name__=='__main__':main()
