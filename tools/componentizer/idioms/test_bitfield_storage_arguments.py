#!/usr/bin/env python3
"""Bitfield memory contracts preserve storage accesses and the source layout."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections
from tools.componentizer.idioms.test_writable_record_arguments import SOURCE as RECORD_SOURCE
SOURCE=RECORD_SOURCE+r'''
struct packed_flags { unsigned low:3, high:5, rest:24; };
struct nested_flags { unsigned before; struct packed_flags flags; void *opaque; };
struct __attribute__((packed)) bitfield_case_pointer_flags { unsigned value:3; void *opaque; };
struct bitfield_case_const_flags { const unsigned value:3; };
struct bitfield_case_owned_flags { unsigned value:3 __attribute__((btf_decl_tag("owner"))); };
unsigned packed_writer(struct packed_flags *p,unsigned n) { p->low=n; if(n&1)p->high=n>>3; return p->rest; }
void volatile_bitfield(volatile struct packed_flags *p,unsigned n) { p->low=n; }
void nested_bitfield(struct nested_flags *p,unsigned n) { p->flags.high=n; }
void pointer_bit_overlap(struct bitfield_case_pointer_flags *p) { *(unsigned *)p=1; }
void const_bitfield(struct bitfield_case_const_flags *p) { ((struct flags *)p)->value=1; }
void owned_bitfield(struct bitfield_case_owned_flags *p) { p->value=1; }
'''
WRITERS=('bitfield_writer','packed_writer','volatile_bitfield','nested_bitfield')
EXCLUDED=('pointer_bit_overlap','const_bitfield','owned_bitfield','nullable','escape','outside','tagged','hidden_pointer')
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--units',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(label,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
  commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 def check(path):
  types=btf_types(path);functions={t['name']:i for i,t in types.items() if t['kind']==12}
  tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
  for name in WRITERS:assert (functions[name],'arg:nonnull',0) in tags,name
  # Other source views may acquire required-memory caller obligations.
  return sections(path.read_bytes())[1]
 (a.out/'source.c').write_text(SOURCE);(a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 common=['clang-18','-O2','-g','-fno-delete-null-pointer-checks','-target','bpf','-mcpu=v3']
 run('image',[*common,'-c',a.out/'source.c','-o',a.out/'image.o'])
 run('unrelated',[*common,'-c',a.out/'unrelated.c','-o',a.out/'unrelated.o'])
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 run('source-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'source.bc','-o',a.out/'source.o'])
 original=sections((a.out/'source.o').read_bytes())[1]
 for profile in ('image','unrelated'):
  env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/(profile+'.o')).resolve()))
  for source,target in [('source',profile+'-typed'),(profile+'-typed',profile+'-twice')]:
   run(target,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(source+'.bc'),'-o',a.out/(target+'.bc')],env)
   run(target+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(target+'.bc'),'-o',a.out/(target+'.o')])
   physical=check(a.out/(target+'.o'))
   assert all(data==physical[name][1] for name,(header,data) in original.items() if header[2]&4)
  assert sections((a.out/(profile+'-typed.o')).read_bytes())[1]['.BTF'][1]==physical['.BTF'][1]
  run(profile+'-instructions',['llvm-diff-18',a.out/'source.bc',a.out/(profile+'-typed.bc')])
  ir=run(profile+'-ir',['llvm-dis-18',a.out/(profile+'-typed.bc'),'-o','-']);assert 'null_pointer_is_valid' in ir
  for line in ir.splitlines():
   if line.startswith('define ') and any('@'+name+'(' in line for name in WRITERS):assert 'nonnull' not in line,line
 # Prepared interfaces retain their required storage through extraction/O2.
 run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared'])
 run('inventory',[a.units.resolve(),'--inventory','--input',a.out/'prepared/linked.bc','--out',a.out/'inventory'])
 manifest=(a.out/'inventory/functions-0.tsv').read_text().splitlines()[1:]
 for name in WRITERS:
  idx=next(row.split('\t')[0] for row in manifest if row.split('\t')[1]==name);unit=a.out/('unit-'+name)
  run(name+'-extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--out',unit,'--start',idx,'--count','1'])
  run(name+'-lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=default<O2>,ebpfos-btf-types,verify',unit/(idx+'.bc'),'-o',unit/'typed.bc'],env)
  run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',unit/'typed.bc','-o',unit/'typed.o'])
  description=btf_types(unit/'typed.o');root=next(i for i,t in description.items() if t['kind']==12 and t['name']==name)
  assert any(t['kind']==17 and t['target']==root and t['name']=='arg:nonnull' and struct.unpack('<i',t['payload'])[0]==0 for t in description.values()),name
 # Equal storage sizes cannot coalesce different logical bitfield widths.
 (a.out/'wrong.c').write_text(SOURCE.replace('unsigned value:3;','unsigned value:4;'))
 run('wrong-source',[*common,'-emit-llvm','-c',a.out/'wrong.c','-o',a.out/'wrong.bc'])
 (a.out/'abi.cpp').write_text(r'''
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Module.h"
#include "component_link/unit_types.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),typed=parseIRFile(argv[2],error,context),wrong=parseIRFile(argv[3],error,context);
 if(!source || !typed || !wrong)return 1;
 for(auto name:{"bitfield_writer","packed_writer","volatile_bitfield","nested_bitfield"})
  if(!component_link::sameUnitSourceTypes(*source->getFunction(name),*typed->getFunction(name)))return 2;
 return component_link::sameUnitSourceTypes(*wrong->getFunction("bitfield_writer"),*typed->getFunction("bitfield_writer")) ? 3 : 0;
}
''')
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader'],text=True).split()
 run('abi-build',['clang++-18',*flags,'-std=c++17','-I'+str(Path(__file__).resolve().parents[1]),a.out/'abi.cpp','-o',a.out/'abi'])
 run('abi',[a.out.resolve()/'abi',a.out/'source.bc',a.out/'image-typed.bc',a.out/'wrong.bc'])
 summary=dict(bitfield_storage_contracts=len(WRITERS),exclusions=len(EXCLUDED),source_abi_and_executable_bytes_retained=True,incompatible_bitfield_layout_rejected=True,idempotent=True,one_body_extraction_tested=True,llvm_nonnull_added=False,stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
