#!/usr/bin/env python3
"""Saved read cursors retain complete input-use and output-storage checks."""
import argparse,json,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
#define OWN __attribute__((btf_decl_tag("owner")))
#define CTX __attribute__((btf_decl_tag("arg:ctx")))
word direct(const char *p,const char **out) { *out=p;return *p; }
word indexed(const char *p,const char **out,word n) { p+=n;*out=p;return *p; }
word loop(const char *p,const char **out,word n) { while(n && *p){++p;--n;}*out=p;return *p; }
word optional(const char *p,const char **out) { if(out)*out=p;return *p; }
word volatile_slot(const char *p,const char *volatile *out) { *out=p;return *p; }
word extent_only(const char *p,const char **out) { return p[1]; }
word source_write(char *p,char **out) { *out=p;return ++*p; }
word atomic_read(const char *p,const char **out) { *out=p;return __atomic_load_n(p,5); }
word atomic_slot(const char *p,const char **out) { __atomic_store_n(out,p,5);return *p; }
word owned_slot(const char *p,const char **out OWN) { *out=p;return *p; }
word const_slot(const char *p,const char *const *out) { *(const char **)out=p;return *p; }
word partial_slot(const char *p,const char **out) { *(const char **)((char *)out+1)=p;return *p; }
word outside_slot(const char *p,const char **out) { out[1]=p;return *p; }
const char *escaped;
word escape(const char *p,const char **out) { *out=p;escaped=p;return *p; }
extern word unknown(const char *);
word unknown_call(const char *p,const char **out) { *out=p;return unknown(p); }
word source_contract(const char *p CTX,const char **out) { *out=p;return *p; }
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--before-source',type=Path,required=True);p.add_argument('--after-source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 root=Path(__file__).resolve().parents[3];commands=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout
 (a.out/'source.c').write_text(SOURCE);run('source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','analysis','transformutils'],text=True).split();rows={}
 for arm,source in [('before',a.before_source),('after',a.after_source)]:
  # Include the selected frozen header tree; the checker itself is identical.
  checker=(a.out/(arm+'.cpp'));checker.write_text(Path(__file__).with_suffix('.cpp').read_text().replace('#include "address_value_arguments.h"','#include "tools/componentizer/idioms/address_value_arguments.h"'))
  run(arm+'-build',['clang++-18','-O1',*flags,'-std=c++17','-I'+str(source.resolve()),'-I'+str(root/'kernel/tools/lib'),checker,'-l:libbpf.so.1','-lelf','-lz','-o',a.out/arm])
  rows[arm]={x[0]:list(map(int,x[1:]))for x in (s.split('\t')for s in run(arm,[a.out/arm,a.out/'source.bc']).splitlines())}
 positive=['direct','indexed','loop','optional','volatile_slot'];excluded=['source_write','atomic_read','atomic_slot','owned_slot','const_slot','partial_slot','outside_slot','escape','unknown_call']
 for n in positive:
  assert rows['before'][n][0:2]==[0,0]and rows['after'][n]==[1,1,1],(n,rows)
  assert rows['before']['physical:'+n]==[0] and rows['after']['physical:'+n]==[1],(n,rows)
 assert rows['before']['physical:extent_only']==[0] and rows['after']['physical:extent_only']==[1],rows
 for n in excluded:
  assert rows['after'][n][0:2]==[0,0],(n,rows['after'][n])
  assert rows['after']['physical:'+n]==[0],(n,rows['after']['physical:'+n])
 assert rows['after']['source_contract'][1]==0,rows['after']['source_contract']
 assert rows['after']['physical:source_contract']==[0],rows['after']['physical:source_contract']
 result=dict(positive=len(positive)+1,excluded=len(excluded)+1,rows=rows,scope='host source-use, slot-layout and inferred-extent ABI controls; no KVM claim');(a.out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
