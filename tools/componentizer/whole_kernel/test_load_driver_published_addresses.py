#!/usr/bin/env python3
"""Existing address contracts never receive diagnostic map-pointer values."""
from pathlib import Path
import argparse,os,re,subprocess,tempfile

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['driver','baseline','btf','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def run(label,argv):
  q=subprocess.run(list(map(str,argv)),capture_output=True,env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve())))
  (a.out/(label+'.log')).write_bytes(q.stdout+q.stderr);q.check_returncode();return q.stdout.decode()
 source=a.out/'source.c'
 source.write_text('''
__attribute__((noinline)) unsigned long address(void *p __attribute__((btf_decl_tag("arg:address")))) { return (unsigned long)p; }
__attribute__((noinline)) unsigned long ordinary(void *p) { return (unsigned long)p; }
__attribute__((noinline)) unsigned long unrelated(void *p __attribute__((btf_decl_tag("arg:unrelated")))) { return (unsigned long)p; }
''')
 run('compile',['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',a.out/'source.bc'])
 for name in ['address','ordinary','unrelated']:
  bodies={}
  for label,driver in [('before',a.baseline),('after',a.driver)]:
   output=a.out/(name+'-'+label+'.bc')
   run(name+'-'+label,[driver,'--input',a.out/'source.bc','--entry',name,'--btf',a.btf,'--out',output,*(['--published-contracts']if label=='after'else[])])
   run(name+'-'+label+'-verify',['opt-18','-passes=verify',output,'-disable-output'])
   run(name+'-'+label+'-body',['llvm-diff-18',a.out/'source.bc',output,name])
   text=run(name+'-'+label+'-text',['llvm-dis-18',output,'-o','-'])
   body=re.search(r'define i32 @__wk_load_test\(.*?\n\}',text,re.S)[0];bodies[label]=body
   if name=='address':
    assert ('@__wk_address_0'in body)==(label=='after'),(name,label,body)
    assert ('@__wk_arg_0'in body)==(label=='before'),(name,label,body)
    if label=='after':assert 'load volatile i64'in body and 'inttoptr i64'in body
  if name!='address':assert bodies['before']==bodies['after'],name
 print('3 parameter roles,6 independent body diffs;existing address bits change only the caller,ordinary/unrelated tags stay unchanged')

if __name__=='__main__':main()
