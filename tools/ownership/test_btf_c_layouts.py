#!/usr/bin/env python3
"""Host diagnostics for source C bounds, bitfield words and C++ observers."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def run(argv,ok=True):
 r=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 if ok:assert not r.returncode,r.stderr
 return r

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write-contract',required=True,type=Path);p.add_argument('--previous-write-contract',required=True,type=Path);p.add_argument('--imports',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='rt-c-layout-') as directory:
  d=Path(directory)
  types='struct bits {unsigned a:4;unsigned :0;unsigned b:3;unsigned :0;unsigned c:2;};struct empty {};struct flex {unsigned count;char bytes[];};struct zero {unsigned count;char bytes[0];};struct parent {struct empty empty;unsigned marker;struct flex *flex;struct zero *zero;};\n'
  (d/'source.c').write_text(types+'struct bits bits_schema;struct flex flex_schema;struct zero zero_schema;\nint bits_source(struct bits *b){return b->a+b->b+b->c;}\nint source(struct parent *p,struct bits *b){return p->marker+p->flex->count+p->zero->count+b->a+b->b+b->c;}\n')
  flags=['-O2','-g','-funsigned-char','-fno-eliminate-unused-debug-types']
  run(['clang-18','-target','bpf',*flags,'-c',d/'source.c','-o',d/'schema.o'])
  run(['clang-18','-target','x86_64-unknown-linux-gnu',*flags,'-emit-llvm','-c',d/'source.c','-o',d/'source.bc'])
  results={}
  for label,tool in [('previous',a.previous_write_contract),('current',a.write_contract)]:
   work=d/label;work.mkdir()
   run([tool.resolve(),'--audit-only','--input',d/'source.bc','--out',work/'audit.bc','--report',work/'writes.tsv','--btf',d/'schema.o','--header',work/'types.h','--type','bits','--type','parent','--type','flex','--type','zero'])
   (work/'observe.c').write_text('#include <stdio.h>\n#include <stddef.h>\n#include "types.h"\nint main(void){printf("%zu %zu %zu %zu %zu %zu\\n",sizeof(struct empty),sizeof(struct parent),offsetof(struct parent,marker),sizeof(struct flex),sizeof(struct zero),offsetof(struct flex,bytes));}\n')
   for language in ('c','c++'):
    target=work/('observe-'+language)
    run(['clang++-18' if language=='c++' else 'clang-18','-x',language,'-O2','-funsigned-char','-Wno-extern-c-compat',work/'observe.c','-o',target])
    results[label+'_'+language]=list(map(int,run([target]).stdout.split()))
   (work/'caller.c').write_text('#include "types.h"\nextern int source(struct parent *,struct bits *);int caller(struct parent *p,struct bits *b){return source(p,b);}\n')
   run(['clang-18','-target','x86_64-unknown-linux-gnu',*flags,'-emit-llvm','-c',work/'caller.c','-o',work/'caller.bc'])
   linked=run([a.imports.resolve(),work/'caller.bc',work/'bound.bc',d/'source.bc'],ok=False)
   assert (linked.returncode==0)==(label=='current'),linked.stderr
   if label=='previous':assert 'logical source prototype' in linked.stderr
   # Isolate bitfield words from the independent empty/flexible cases.
   bits_caller='#include "types.h"\nextern int bits_source(struct bits *);int bits_caller(struct bits *b){return bits_source(b);}\n'
   (work/'bits-caller.c').write_text(bits_caller)
   run(['clang-18','-target','x86_64-unknown-linux-gnu',*flags,'-emit-llvm','-c',work/'bits-caller.c','-o',work/'bits-caller.bc'])
   bits_link=run([a.imports.resolve(),work/'bits-caller.bc',work/'bits-bound.bc',d/'source.bc'],ok=False)
   assert (bits_link.returncode==0)==(label=='current'),bits_link.stderr
   if label=='previous':assert 'logical source prototype' in bits_link.stderr
   else:
    text=(work/'types.h').read_text();bad=text.replace('\tunsigned int :0;\n','');assert text!=bad
    (work/'bad-types.h').write_text(bad);(work/'bad-caller.c').write_text(bits_caller.replace('"types.h"','"bad-types.h"'))
    run(['clang-18','-target','x86_64-unknown-linux-gnu',*flags,'-emit-llvm','-c',work/'bad-caller.c','-o',work/'bad-caller.bc'])
    refused=run([a.imports.resolve(),work/'bad-caller.bc',work/'bad-bound.bc',d/'source.bc'],ok=False)
    assert refused.returncode and 'logical source prototype' in refused.stderr
  assert results['current_c']==results['current_c++']==results['previous_c']==[0,24,0,4,4,4],results
  assert results['previous_c++'][0]==1 and results['previous_c++'][2]==4,results
 print(json.dumps(dict(layouts=results,observed_c_cpp_drift_reproduced=True,source_flexible_bound_roundtrip=True,previous_zero_bound_refused=True,explicit_zero_bound_retained=True,source_bitfield_allocation_units_retained=True,bitfield_only_previous_refused=True,removed_bitfield_barriers_refused=True,scope='host header and import diagnostics; no KVM claim')))
if __name__=='__main__':main()
