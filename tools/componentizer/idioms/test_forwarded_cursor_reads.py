#!/usr/bin/env python3
"""Prepared read-result forwarding closes caller result uses and rechecks definitions."""
from pathlib import Path
import argparse,json,subprocess
SOURCE=r'''
typedef unsigned long word;
extern word prepared_number(const char *,const char **);
extern const char *prepared_view(const char *);
extern word prepared_bits(const char *);
extern unsigned prepared_narrow(const char *);
extern word unknown(const char *);
const char *view_model(const char *p) {return p;}
word stale_body(const char *p) {*(char *)p=1;return *p;}
word test_scalar(const char **slot) {const char *p=*slot;return *p+prepared_number(p,slot);}
word test_offset(const char **slot,word n) {const char *p=*slot+n;return *p+prepared_number(p,slot);}
word test_pointer_result(const char **slot) {const char *p=*slot;return *p+*prepared_view(p);}
word test_word_result(const char **slot) {const char *p=*slot;return *p+*(const char *)prepared_bits(p);}
word test_volatile(const char **slot) {const char *p=*slot;return *(const volatile char *)p+prepared_number(p,slot);}
word test_unknown(const char **slot) {const char *p=*slot;return *p+unknown(p);}
word test_source_write(const char **slot) {const char *p=*slot;*(char *)p=3;return *p+prepared_number(p,slot);}
word test_return_write(const char **slot) {const char *p=*slot;*(char *)prepared_view(p)=2;return *p;}
word test_word_write(const char **slot) {const char *p=*slot;*(char *)prepared_bits(p)=2;return *p;}
word test_narrow_result(const char **slot) {const char *p=*slot;return *p+*(const char *)(word)prepared_narrow(p);}
extern void escape(const char *);
word test_return_escape(const char **slot) {const char *p=*slot;escape(prepared_view(p));return *p;}
word test_return_atomic(const char **slot) {const char *p=*slot;return *p+__atomic_load_n(prepared_view(p),5);}
word test_stale_definition(const char **slot) {const char *p=*slot;return *p+stale_body(p);}
word forward_scalar(const char *p) {return prepared_number(p,0);}
word forward_pointer(const char *p) {return *prepared_view(p);}
word forward_word(const char *p) {return *(const char *)prepared_bits(p);}
word forward_write(const char *p) {*(char *)prepared_view(p)=3;return 1;}
word forward_stale(const char *p) {return stale_body(p);}
word forward_narrow(const char *p) {return *(const char *)(word)prepared_narrow(p);}
word forward_unknown(const char *p) {return unknown(p);}
word forward_explicit(const char *p __attribute__((btf_decl_tag("arg:ctx")))) {return prepared_number(p,0);}
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--before-source',type=Path,required=True);p.add_argument('--after-source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);root=Path(__file__).resolve().parents[3];commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout
 (a.out/'source.c').write_text(SOURCE);run('source',['clang-18','-O1','-g','-fno-inline','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']);flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','analysis','transformutils'],text=True).split();rows={}
 for arm,source in [('before',a.before_source),('after',a.after_source)]:
  cpp=a.out/(arm+'.cpp');cpp.write_text(Path(__file__).with_suffix('.cpp').read_text().replace('#include "checked_pointer_reads.h"','#include "tools/componentizer/idioms/checked_pointer_reads.h"').replace('#include "readonly_argument_contracts.h"','#include "tools/componentizer/idioms/readonly_argument_contracts.h"'));run(arm+'-build',['clang++-18','-O1',*flags,'-std=c++17',*(['-DCANDIDATE']if arm=='after'else[]),'-I'+str(source.resolve()),'-I'+str(root/'kernel/tools/lib'),cpp,'-l:libbpf.so.1','-lelf','-lz','-o',a.out/arm]);rows[arm]={x[0]:list(map(int,x[1:]))for x in (line.split('\t')for line in run(arm,[a.out/arm,a.out/'source.bc']).splitlines())}
 positive=['test_scalar','test_offset','test_pointer_result','test_word_result','test_volatile'];negative=['test_unknown','test_source_write','test_return_write','test_word_write','test_narrow_result','test_return_escape','test_return_atomic','test_stale_definition']
 for n in positive:assert rows['before'][n][0]==0 and rows['after'][n][0]==1,(n,rows)
 for n in negative:assert rows['after'][n][0]==0,(n,rows)
 for n in ['forward_scalar','forward_pointer']:assert rows['before'][n]==[0] and rows['after'][n]==[1],(n,rows)
 for n in ['forward_word','forward_write','forward_stale','forward_narrow','forward_unknown']:assert rows['after'][n]==[0],(n,rows)
 for n in ['forward_scalar','forward_pointer']:assert rows['after']['contract:'+n]==[1],(n,rows)
 for n in ['forward_word','forward_write','forward_stale','forward_narrow','forward_unknown','forward_explicit']:assert rows['after']['contract:'+n]==[0],(n,rows)
 result=dict(positive=len(positive)+4,excluded=len(negative)+11,rows=rows,scope='host closed-use and entry-profile controls; no execution claim');(a.out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
