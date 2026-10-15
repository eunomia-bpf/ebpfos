#!/usr/bin/env python3
"""A VAR's declared typedef names its write authority, not its stripped layout."""
import argparse, csv, hashlib, json, subprocess
from pathlib import Path

IMAGE = r'''
#include <bpf/btf.h>
#include <cassert>
#include <cstdio>
int main(int argc, char **argv) {
  auto *b=btf__new_empty(); assert(b);
  int word=btf__add_int(b,"unsigned long",8,0);
  int record=btf__add_struct(b,"sample",8);
  assert(btf__add_field(b,"counter",word,0,0)>=0);
  int alias=btf__add_typedef(b,"sample_alias",record);
  int other=btf__add_typedef(b,"other_alias",record);
  int first=btf__add_var(b,"first",BTF_VAR_GLOBAL_ALLOCATED,alias);
  int second=btf__add_var(b,"second",BTF_VAR_GLOBAL_ALLOCATED,other);
  int bad=btf__add_var(b,"bad",BTF_VAR_GLOBAL_ALLOCATED,alias);
  int constant=btf__add_const(b,alias);
  int readonly=btf__add_var(b,"readonly",BTF_VAR_GLOBAL_ALLOCATED,constant);
  assert(btf__add_datasec(b,".data",32)>0);
  assert(btf__add_datasec_var_info(b,first,0,8)>=0);
  assert(btf__add_datasec_var_info(b,second,8,8)>=0);
  assert(btf__add_datasec_var_info(b,bad,16,8)>=0);
  assert(btf__add_datasec_var_info(b,readonly,24,8)>=0);
  unsigned bytes;auto *data=btf__raw_data(b,&bytes);
  auto *file=fopen(argv[1],"wb");assert(file);
  assert(fwrite(data,1,bytes,file)==bytes);assert(!fclose(file));
  printf("{\"record\":%d,\"first\":%d,\"second\":%d}\n",record,alias,other);
  btf__free(b);
}
'''
SOURCE = '''
struct sample { unsigned long counter; };
typedef struct sample sample_alias;
typedef struct sample other_alias;
extern sample_alias first __attribute__((section(".ksyms")));
extern other_alias second __attribute__((section(".ksyms")));
extern struct different { unsigned long other; } bad __attribute__((section(".ksyms")));
extern const sample_alias readonly __attribute__((section(".ksyms")));
void normal(void) { first.counter=7; }
void atomic(void) { __sync_fetch_and_add(&second.counter,3); }
void incompatible(void) { bad.other=7; }
void constant(void) { *(volatile unsigned long *)&readonly=7; }
'''

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['before','after','include','out']:
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args):
        args=list(map(str,args));q=subprocess.run(args,capture_output=True)
        commands.append(dict(argv=args,rc=q.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands))
        (a.out/(label+'.log')).write_bytes(q.stdout+q.stderr)
        q.check_returncode();return q.stdout
    (a.out/'image.cpp').write_text(IMAGE)
    run('cc',['clang++-18','-I'+str(a.include.resolve()),a.out/'image.cpp','-l:libbpf.so.1','-o',a.out/'image'])
    types=json.loads(run('image',[a.out.resolve()/'image',a.out/'native.btf']))
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    original=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()
    tables={}
    for label,tool in [('before',a.before),('after',a.after)]:
        run(label,[tool.resolve(),'--input',a.out/'source.bc','--btf',a.out/'native.btf',
                   '--table',a.out/(label+'.scalar'),'--report',a.out/(label+'.sites'),
                   '--pointer-table',a.out/(label+'.pointers'),'--nullability',a.out/(label+'.nulls'),
                   '--load-table',a.out/(label+'.fields')])
        tables[label]=[(r['function'],int(r['btf_id']),int(r['offset']),int(r['size']))
                       for r in csv.DictReader((a.out/(label+'.fields')).open(),delimiter='\t')]
    assert set(tables['before'])=={('normal',types['record'],0,8),('atomic',types['record'],0,8)},tables
    assert set(tables['after'])=={('normal',types['first'],0,8),('atomic',types['second'],0,8)},tables
    for suffix in ['scalar','pointers','nulls']:
        assert (a.out/('before.'+suffix)).read_bytes()==(a.out/('after.'+suffix)).read_bytes(),suffix
    assert original==hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()
    result=dict(exact_typedef_destinations=2,incompatible_and_const_refused=2,
                scalar_pointer_nullability_unchanged=True,source_unchanged=True)
    (a.out/'checks.json').write_text(json.dumps(result));print(json.dumps(result))

if __name__=='__main__':main()
