import shutil
from tests.toolchain import build
#!/usr/bin/env python3
"""Check compiled aggregate roots and constant-expression pointer field accesses."""
import argparse,json,os,tempfile
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[3]
def run(*args, **kwargs):
 result=subprocess.run(list(map(str,args)),capture_output=True,text=True,**kwargs)
 if result.returncode: raise RuntimeError(result.stdout+result.stderr)
 return result
from tools.componentizer.tests.test_elf_types import sections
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
struct bank source_records[2];
struct bank source_single;
struct bank component_records[2];
#ifdef SOURCE_BTF
struct child source_child;
#endif
#ifndef SOURCE_BTF
struct child *load_record(void) { return source_records[1].p; }
struct child *load_single(void) { return source_single.p; }
unsigned long load_bits(void) { return (unsigned long)source_records[1].p; }
unsigned int load_truncated(void) { return (unsigned long)source_records[1].p; }
struct child *load_union(void) { return source_records[1].choice.p; }
struct child *load_negative(void) { return *(struct child **)((char *)source_records-8); }
struct child *load_component(void) { return component_records[1].p; }
#endif
'''
UNION_SOURCE=r'''
struct child { unsigned long value; struct child *next; };
union padded_scalar { unsigned long alignment; unsigned char bytes[32]; };
union padded_record { struct { unsigned long word; } alignment; unsigned char bytes[32]; };
union padded_pointer { struct child *alignment; unsigned char bytes[32]; };
union hidden_pointer { unsigned long alignment; struct child *pointers[4]; };
union padded_scalar scalar_union;
union padded_record record_union;
union padded_pointer pointer_union;
union hidden_pointer hidden_pointer_union;
struct gap {unsigned long :64;unsigned long value;} gap_record;
struct tail {unsigned long value;unsigned long :64;} tail_record;
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='btf-source-storage-') as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DSOURCE_BTF','-c',w/'fixture.c','-o',w/'image.o');source_bytes=(w/'image.o').read_bytes()
  flags=run('llvm-config','--cxxflags','--ldflags','--system-libs','--libs','core','passes','irreader','bitwriter').stdout.split();lib=ROOT/'.build/libbpf-syscall-probe/build'
  shutil.copy2(build('tests/test_btf_storage.cpp'), w / 'inspect')
  run(w/'inspect','--duplicate',w/'image.o',w/'ambiguous.btf')
  (w/'union-fixture.c').write_text(UNION_SOURCE)
  run('clang','-O1','-g','-target','bpf','-c',w/'union-fixture.c','-o',w/'union-image.o')
  run('clang','-O1','-g','-target','bpf','-emit-llvm','-c',w/'union-fixture.c','-o',w/'union-source.bc')
  print(run(w/'inspect','--padded-unions',w/'union-source.bc',w/'union-image.o').stdout.strip())
  for case,defines,mode,btf,roots,expected in [
   ('precise',[],'precise','image.o',3,'records'),
   ('forward',['-DFORWARD_CHILD'],'precise','image.o',3,'records'),
   ('integer_expression',[],'integer-expression','image.o',3,'records'),
   ('missing',[],'missing','image.o',1,'none'),
   ('extern',[],'extern','image.o',1,'none'),
   ('expression',[],'expression','image.o',1,'none'),
   ('wrong_source',['-DWRONG_SOURCE'],'precise','image.o',0,'all-invalid'),
   ('wrong_ir',[],'wrong-ir','image.o',0,'all-invalid'),
   ('wrong_bound',[],'wrong-bound','image.o',2,'single'),
   ('ambiguous',[],'precise','ambiguous.btf',2,'single')]:
   run('clang','-O1','-g','-emit-llvm',*defines,'-c',w/'fixture.c','-o',w/'frontend.bc');run(w/'inspect','--prepare',w/'frontend.bc',w/'source.bc',mode)
   env={**os.environ,'EBPFOS_TYPE_BTF':str(w/btf)};plugin='-load-pass-plugin='+str(a.plugin.resolve())
   report=json.loads(run('opt',plugin,'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'typed.bc',env=env).stdout)
   assert report['global_storage_roots']==roots,(case,report);run(w/'inspect','--check',w/'typed.bc',w/'image.o',expected)
   second=json.loads(run('opt',plugin,'-passes=ebpfos-btf-types,verify',w/'typed.bc','-o',w/'twice.bc',env=env).stdout);assert report==second,(case,report,second)
   for variant in ['source','typed','twice']:run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(variant+'.bc'),'-o',w/(variant+'.o'))
   before=sections((w/'source.o').read_bytes())[1];after=sections((w/'typed.o').read_bytes())[1];twice=sections((w/'twice.o').read_bytes())[1]
   assert before['.BTF'][1]==after['.BTF'][1]==twice['.BTF'][1],case
   assert all(data==after[n][1]==twice[n][1] for n,(header,data) in before.items() if header[2]&4),case
   assert (w/'image.o').read_bytes()==source_bytes
   fallback=json.loads(run(w/'inspect','--debug-roots',w/'source.bc',w/btf,'report').stdout)
   if case in ('precise','forward','integer_expression'):
    assert fallback=={'strict':2,'debug':3,'linked_record':True},(case,fallback)
   if case in ('missing','extern','expression','wrong_source','wrong_ir'):
    assert not fallback['linked_record'],(case,fallback)
   print(case,'PASS',report,flush=True)
