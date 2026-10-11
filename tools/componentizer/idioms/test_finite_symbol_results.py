#!/usr/bin/env python3
"""Finite result decoding preserves bytes, NULL, identity and source effects."""
import argparse, csv, json, re, subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
static const unsigned char a[] = "first-buffer";
static const unsigned char b[] = "second-buffer";
volatile word effects;
static volatile word mutable_a[2],mutable_b[2];
static __attribute__((noinline)) volatile word *chosen_mutable(unsigned n) {
 switch(n&3) {case 0:return mutable_a;case 1:return mutable_b;
             case 2:return mutable_a+1;default:return 0;}
}
static __attribute__((noinline)) const unsigned char *chosen(unsigned n) {
 effects = effects * 3 + n;
 switch (n & 3) {case 0:return a;case 1:return b;case 2:return a+2;default:return 0;}
}
static __attribute__((noinline)) const unsigned char *one_past(unsigned n) {return n ? a+sizeof(a):a;}
__attribute__((noinline)) const unsigned char *public_result(void) {return a;}
unsigned char mutable_data[16];
const unsigned char *mutable_result(void) {return mutable_data;}
const unsigned char *incoming(const unsigned char *p) {return p;}
const unsigned char *dynamic(unsigned n) {return a+n;}
const unsigned char *integer_address(word n) {return (const unsigned char *)n;}
const unsigned char *escaped(void) {return b;}
const unsigned char *(*callback)(void) = escaped;
static inline void observe_symbols(const word in[5],word out[6]) {
 effects=in[1];
 const unsigned char *p=chosen((unsigned)in[0]);
 out[0]=p ? 1:0;
 out[1]=p ? p[0] | ((word)p[1]<<8) | ((word)p[2]<<16) : 0;
 out[2]=(p==a) | ((word)(p==b)<<1) | ((word)(p==a+2)<<2);
 out[3]=effects;
 out[4]=(word)(one_past((unsigned)in[2])-a);
 out[5]=(word)(one_past(0)==a);
 mutable_a[0]=in[1];mutable_a[1]=in[2];mutable_b[0]=in[3];mutable_b[1]=in[4];
 volatile word *q=chosen_mutable((unsigned)in[0]);
 if(q)*q^=in[3];
 out[1]^=q ? *q : 37;
 out[2]^=((word)(q==mutable_a)<<3) | ((word)(q==mutable_b)<<4) | ((word)(q==mutable_a+1)<<5);
 out[3]^=mutable_a[0]^mutable_a[1]^mutable_b[0]^mutable_b[1];
}
struct request {word argument[5],result;};
__attribute__((section("syscall"),noinline)) int __v_scalar_driver(struct request *r) {
 word out[6];observe_symbols(r->argument,out);
 for(unsigned i=0;i<5;++i)r->argument[i]=out[i];
 r->result=out[5];return 0;
}
'''
HOST = r'''
#include <stdio.h>
typedef unsigned long word;
struct request {word argument[5],result;};
int __v_scalar_driver(struct request *);
int main(void) {
 for(word i=0;i<8192;++i) {
  struct request r={{i,i*0x9e3779b97f4a7c15UL,i&1},0};__v_scalar_driver(&r);
  for(unsigned j=0;j<5;++j)printf("%lx ",r.argument[j]);
  printf("%lx\n",r.result);
 }
}
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--lower',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--units',type=Path)
    p.add_argument('--linker',type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE);(a.out/'host.c').write_text(HOST)
    run('relative-source',['clang-18','-O2','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'relative.bc'])
    run('relative-lower',[a.lower.resolve(),a.out/'relative.bc',a.out/'relative-candidate.bc'])
    relative=run('relative-ir',['llvm-dis-18',a.out/'relative-candidate.bc','-o','-'])
    assert re.search(r'^define .*ptr @chosen\(',relative,re.M)
    run('source',['clang-18','-fno-jump-tables','-O2','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run('lower',[a.lower.resolve(),a.out/'source.bc',a.out/'candidate.bc'])
    run('twice',[a.lower.resolve(),a.out/'candidate.bc',a.out/'twice.bc'])
    original=run('original-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
    revised=run('candidate-ir',['llvm-dis-18',a.out/'candidate.bc','-o','-'])
    twice=run('twice-ir',['llvm-dis-18',a.out/'twice.bc','-o','-'])
    def body(text,name):
        return re.search(r'^define [^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',text,re.M|re.S).group(1)
    for name in ('chosen','one_past','chosen_mutable'):
        assert re.search(r'^define .*i32 @'+name+r'\(',revised,re.M),name
        assert 'ret ptr' not in body(revised,name)
        assert body(revised,name).count('store volatile ')==body(original,name).count('store volatile ')
        assert body(revised,name)==body(twice,name),name
    for name in ('mutable_result','incoming','dynamic','integer_address','escaped','public_result'):
        assert re.search(r'^define .*ptr @'+name+r'\(',revised,re.M),name
    # Exercise graph exclusions after the calling-convention eligibility check,
    # without changing the C ABI or execution of the representative control.
    excluded=('incoming','dynamic','integer_address','escaped')
    eligibility=original
    for name in (*excluded,'mutable_result'):
        eligibility=re.sub(r'^define dso_local (?=[^\n]*@'+name+r'\()',
            'define dso_local fastcc ',eligibility,flags=re.M)
    (a.out/'eligibility.ll').write_text(eligibility)
    run('eligibility-source',['opt-18','-passes=verify',a.out/'eligibility.ll','-o',a.out/'eligibility.bc'])
    run('eligibility-lower',[a.lower.resolve(),a.out/'eligibility.bc',a.out/'eligibility-candidate.bc'])
    eligibility=run('eligibility-ir',['llvm-dis-18',a.out/'eligibility-candidate.bc','-o','-'])
    for name in excluded:
        assert re.search(r'^define .*fastcc .*ptr @'+name+r'\(',eligibility,re.M),name
    assert re.search(r'^define .*fastcc .*i32 @mutable_result\(',eligibility,re.M)
    assert 'ptrtoint' not in body(revised,'chosen')
    assert '"ebpfos.symbol.results"=' in revised and '!ebpfos.source.value-abi' in revised
    for label,source in [('baseline','source.bc'),('candidate','candidate.bc')]:
        run(label+'-build',['clang-18','-O2',a.out/'host.c',a.out/source,'-o',a.out/label])
    before=run('baseline-execution',[a.out.resolve()/'baseline'])
    after=run('candidate-execution',[a.out.resolve()/'candidate'])
    assert before==after
    if a.units and a.linker:
        run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared'])
        run('extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--out',a.out/'units',
            '--select-function=chosen','--select-function=one_past','--select-function=chosen_mutable','--select-function=__v_scalar_driver'])
        rows=list(csv.DictReader((a.out/'units/functions-0.tsv').open(),delimiter='\t'))
        ids={row['function']:row['id'] for row in rows}
        # One storage definition for the same shared effects symbol. Imported
        # units keep every read/write but reference the callee-owned definition.
        for name in ('__v_scalar_driver','one_past'):
            unit=a.out/'units'/(ids[name]+'.bc')
            text=run(name+'-unit-ir',['llvm-dis-18',unit,'-o','-'])
            text=text.replace('@effects = dso_local global i64 0,',
                              '@effects = external dso_local global i64,')
            if name=='__v_scalar_driver':
                for symbol in ('mutable_a','mutable_b'):
                    text=text.replace('@'+symbol+' = dso_local global [2 x i64] zeroinitializer,',
                                      '@'+symbol+' = external dso_local global [2 x i64],')
            (a.out/(name+'-bound.ll')).write_text(text)
            run(name+'-state-binding',['opt-18','-passes=verify',a.out/(name+'-bound.ll'),'-o',unit])
        members=('__v_scalar_driver','chosen','one_past','chosen_mutable')
        (a.out/'members').write_text('\n'.join(members)+'\n')
        for target in ('chosen','chosen_mutable'):
            callee=run(target+'-callee-ir',['llvm-dis-18',a.out/'units'/(ids[target]+'.bc'),'-o','-'])
            convention=re.search(r'"ebpfos.symbol.results"="([^"]*)"',callee).group(0)
            for variant,text in [('matching',callee),('missing',callee.replace(convention,'')),
                                 ('different-order',callee.replace(convention,'"ebpfos.symbol.results"="N;"'))]:
                label=target+'-'+variant
                (a.out/(label+'.ll')).write_text(text)
                run(label+'-ir',['opt-18','-passes=verify',a.out/(label+'.ll'),'-o',a.out/(label+'.bc')])
                (a.out/'index.tsv').write_text('function\tunit\n'+''.join(
                    name+'\t'+(label+'.bc' if name==target else 'units/'+ids[name]+'.bc')+'\n'
                    for name in members))
                argv=list(map(str,[a.linker.resolve(),'--members',(a.out/'members').resolve(),
                    '--units',(a.out/'index.tsv').resolve(),'--out',(a.out/(label+'-linked.bc')).resolve(),
                    '--graph',(a.out/(label+'-graph.tsv')).resolve()]))
                result=subprocess.run(argv,capture_output=True,text=True)
                (a.out/(label+'-link.log')).write_text(result.stdout+result.stderr)
                commands.append(dict(label=label+'-link',argv=argv,rc=result.returncode))
                assert (result.returncode==0)==(variant=='matching'),label
                if variant!='matching':assert 'source type mismatch: '+target in result.stderr,label
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    summary=dict(host_pairs=8192,mismatches=0,lowered=3,
        public_c_results_unchanged=6,private_graph_exclusions=4,forced_fast_mutable_lowered=True,
        source_effects_preserved=True,null_and_identity=True,one_past_identity=True,
        mutable_contents_and_writes=True,
        idempotent=True,unit_link_checks=bool(a.units and a.linker),kvm_execution=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))

if __name__=='__main__':main()
