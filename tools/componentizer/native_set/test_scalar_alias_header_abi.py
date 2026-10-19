#!/usr/bin/env python3
"""Retained plugins and rebuilt consumers must agree on symbol-table storage."""
import argparse,ctypes,gzip,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['before-header','after-header','initial-header','image','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True)
  (a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));commands.append(dict(label=label,argv=argv,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','object'],text=True).split()
 producer='''#include HEADER
using Table=ebpfos::native_set::StaticDataIdentities;
extern "C" void *make_table(const char *path){return new Table(path);}
extern "C" void free_table(void *table){delete static_cast<Table *>(table);}
extern "C" bool original_allocation(void *table){return bool(static_cast<Table *>(table)->namedAllocation("backing",8));}
'''
 consumer='''#include HEADER
extern "C" bool resolve_alias(void *table){auto found=static_cast<ebpfos::native_set::StaticDataIdentities *>(table)->linkerAlias("visible",8);return found && found->name=="backing";}
'''
 for name,header,body in [('producer',a.before_header,producer),('initial',a.initial_header,consumer),('corrected',a.after_header,consumer)]:
  source=a.out/(name+'.cpp');source.write_text(body.replace('HEADER',json.dumps(str(header.resolve()))))
  run(name+'-build',['clang++-18','-O2','-shared','-fPIC','-Wl,-z,defs',*flags,'-std=c++17',source,'-o',a.out/(name+'.so')])
 old=ctypes.CDLL(str((a.out/'producer.so').resolve()));old.make_table.argtypes=[ctypes.c_char_p];old.make_table.restype=ctypes.c_void_p;old.free_table.argtypes=[ctypes.c_void_p];old.original_allocation.argtypes=[ctypes.c_void_p];old.original_allocation.restype=ctypes.c_bool
 table=old.make_table(str(a.image.resolve()).encode());assert table
 results=[]
 try:
  assert old.original_allocation(table)
  for name,expected in [('initial',False),('corrected',True)]:
   library=ctypes.CDLL(str((a.out/(name+'.so')).resolve()));library.resolve_alias.argtypes=[ctypes.c_void_p];library.resolve_alias.restype=ctypes.c_bool;value=bool(library.resolve_alias(table));assert value==expected,(name,value)
   results.append(dict(producer='retained before header',consumer=name,alias_resolved=value,expected=expected,kernel_execution=False))
 finally:old.free_table(table)
 (a.out/'checks.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
if __name__=='__main__':main()
