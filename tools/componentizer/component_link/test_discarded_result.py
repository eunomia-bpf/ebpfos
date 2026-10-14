#!/usr/bin/env python3
"""Check the observed void implementation against its original int C contract."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--imports',required=True,type=Path);p.add_argument('--previous-imports',required=True,type=Path);p.add_argument('--provider',required=True,type=Path);p.add_argument('--include',required=True,type=Path);a=p.parse_args();results=[]
 with tempfile.TemporaryDirectory(prefix='rt-discarded-result-') as directory:
  d=Path(directory)
  def invoke(args):return subprocess.run([str(x) for x in args],text=True,capture_output=True)
  prefix='#include "fileref_types.h"\n'
  cases={
   'discard':('extern int init_file(struct file *,int,const struct cred *);\nvoid caller(struct file *f,const struct cred *c){init_file(f,7,c);}',True),
   'two_discarded':('extern int init_file(struct file *,int,const struct cred *);\nvoid caller(struct file *f,const struct cred *c){init_file(f,7,c);init_file(f,8,c);}',True),
   'used_result':('extern int init_file(struct file *,int,const struct cred *);\nint caller(struct file *f,const struct cred *c){return init_file(f,7,c);}',False),
   'one_used_result':('extern int init_file(struct file *,int,const struct cred *);\nint caller(struct file *f,const struct cred *c){init_file(f,7,c);return init_file(f,8,c);}',False),
   'address_escape':('extern int init_file(struct file *,int,const struct cred *);\nint (*slot)(struct file *,int,const struct cred *)=init_file;\nvoid caller(struct file *f,const struct cred *c){init_file(f,7,c);}',False),
   'wrong_logical_result':('extern unsigned init_file(struct file *,int,const struct cred *);\nvoid caller(struct file *f,const struct cred *c){init_file(f,7,c);}',False),
   'wrong_argument_width':('extern int init_file(struct file *,long,const struct cred *);\nvoid caller(struct file *f,const struct cred *c){init_file(f,7,c);}',False),
   'wrong_record':('extern int init_file(struct cred *,int,const struct cred *);\nvoid caller(struct cred *f,const struct cred *c){init_file(f,7,c);}',False),
   'matching_boolean':('extern _Bool __file_ref_put(file_ref_t *,unsigned long);\n_Bool caller(file_ref_t *f,unsigned long n){return __file_ref_put(f,n);}',True),
  }
  for name,(body,admitted) in cases.items():
   source=d/(name+'.c');source.write_text(prefix+body+'\n');bc=d/(name+'.bc');bound=d/(name+'-bound.bc')
   r=invoke(['clang-18','-target','x86_64-unknown-linux-gnu','-O1','-g','-fshort-wchar','-funsigned-char','-fno-eliminate-unused-debug-types','-I',a.include,'-emit-llvm','-c',source,'-o',bc]);assert r.returncode==0,r.stderr
   r=invoke([a.imports,bc,bound,a.provider]);assert (r.returncode==0)==admitted,(name,r.stdout,r.stderr)
   if admitted:
    r=invoke(['opt-18','-passes=verify',bound,'-disable-output']);assert r.returncode==0,r.stderr
    ll=invoke(['llvm-dis-18',bound,'-o','-']).stdout
    if name!='matching_boolean':assert 'call void @init_file(' in ll and 'call i32 @init_file(' not in ll
   else:assert 'incompatible logical source prototype' in r.stderr,(name,r.stderr)
   results.append(dict(case=name,result='accepted' if admitted else 'refused'))
   old=invoke([a.previous_imports,bc,d/(name+'-previous.bc'),a.provider]);assert (old.returncode==0)==(name=='matching_boolean'),(name,old.stdout,old.stderr)
  print(json.dumps(dict(cases=results,old_valid_discard_refusals=2,new_valid_discard_bindings=2,invalid_refusals=6,matching_result_control=1)))
if __name__=='__main__':main()
