#!/usr/bin/env python3
"""Close cursor reads through exact scalar record fields and optimized local bindings."""
from pathlib import Path
import argparse,json,subprocess
SOURCE=r'''
typedef unsigned long word;
#define OWN __attribute__((btf_decl_tag("owner")))
struct stream { const char *p,*start; unsigned used; };
word cursor(struct stream *s,word n) { const char *p=s->p;word v=p[n];s->used=(unsigned)(p-s->start);s->p=p+n;return v; }
word volatile_count(struct stream *s,word n) { const char *p=s->p;word v=p[n];*(volatile unsigned *)&s->used=(unsigned)(p-s->start);s->p=p+n;return v; }
struct nested { struct stream stream; word extra; };
word nested(struct nested *s,word n) { const char *p=s->stream.p;word v=p[n];s->stream.used=(unsigned)(p-s->stream.start);s->stream.p=p+n;return v; }
struct qualified {const char *p;const unsigned used;};
word const_field(struct qualified *s) { *(unsigned *)&s->used=(unsigned long)s->p;return 0; }
struct tagged {const char *p;unsigned used OWN;};
word owned_field(struct tagged *s) {s->used=(unsigned long)s->p;return 0;}
word owned_argument(struct stream *s OWN) {s->used=(unsigned long)s->p;return 0;}
word pointer_field(struct stream *s) {*(word *)&s->p=(word)s->p;return 0;}
word crossed_field(struct stream *s) {*(word *)((char *)s+12)=(word)s->p;return 0;}
word outside_field(struct stream *s) {*(word *)((char *)s+24)=(word)s->p;return 0;}
word atomic_field(struct stream *s) {__atomic_store_n(&s->used,(unsigned long)s->p,5);return 0;}
word cursor_write(struct stream *s) {const char *p=s->p;*(char *)p=3;s->used=(unsigned long)p;return *p;}
extern void output(const char *,const char **);
word local_slot(const char *p) {const char *end=0;output(p,&end);return *end;}
word local_offset(const char *p) {const char *end=0;output(p,&end);return *end;}
word local_double_deref(const char *p) {const char *end=0;output(p,&end);return *end;}
word local_wrong_size(const char *p) {const char *end=0;output(p,&end);return *end;}
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--before-source',type=Path,required=True);p.add_argument('--after-source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);root=Path(__file__).resolve().parents[3];commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout
 (a.out/'source.c').write_text(SOURCE);run('source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']);flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','analysis','transformutils'],text=True).split();rows={}
 for arm,source in [('before',a.before_source),('after',a.after_source)]:
  cpp=a.out/(arm+'.cpp');cpp.write_text(Path(__file__).with_suffix('.cpp').read_text().replace('#include "address_value_arguments.h"','#include "tools/componentizer/idioms/address_value_arguments.h"').replace('#include "../component_link/promoted_pointer_debug.h"','#include "tools/componentizer/component_link/promoted_pointer_debug.h"'))
  run(arm+'-build',['clang++-18','-O1',*flags,'-std=c++17','-I'+str(source.resolve()),'-I'+str(root/'kernel/tools/lib'),cpp,'-l:libbpf.so.1','-lelf','-lz','-o',a.out/arm]);rows[arm]={x[0]:list(map(int,x[1:]))for x in (line.split('\t')for line in run(arm,[a.out/arm,a.out/'source.bc']).splitlines())}
 for name in ['cursor','volatile_count','nested']:
  assert rows['before'][name][0:2]==[0,0]and rows['after'][name][0:2]==[1,1],(name,rows)
 for name in ['const_field','owned_field','owned_argument','pointer_field','crossed_field','outside_field','atomic_field']:
  assert rows['after'][name][0]==0,(name,rows)
 assert rows['after']['cursor_write'][1]==0,rows
 assert rows['before']['local_slot'][2]==0 and rows['after']['local_slot'][2]==1,rows
 for name in ['local_offset','local_double_deref','local_wrong_size']:assert rows['after'][name][2]==0,(name,rows)
 result=dict(positive=4,excluded=11,rows=rows,scope='host source-layout and closed-use controls; execution measured separately in KVM');(a.out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
