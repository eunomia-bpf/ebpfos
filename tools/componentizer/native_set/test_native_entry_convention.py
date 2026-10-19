#!/usr/bin/env python3
"""Check closed native call ABI changes, refusals, IPO and complete host state."""
import argparse,json,subprocess
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-tool',type=Path,required=True)
    parser.add_argument('--reservation-tool',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def run(label,command):
        command=list(map(str,command));result=subprocess.run(command,capture_output=True)
        (out/(label+'.log')).write_bytes(result.stdout+result.stderr)
        assert not result.returncode,(label,result.returncode,result.stderr.decode())
        return result.stdout
    (out/'fixture.c').write_text('''
typedef unsigned long word;
struct object {word value,guard;};
static __attribute__((noinline)) word fixture_six(word a,word b,word c,word d,word e,word f)
{return (a*33+b)^(c*17+d)^(e*7+f);}
static __attribute__((noinline)) word fixture_pointers(struct object *a,struct object *b,int n)
{word x=a->value;a->value=x+(unsigned)n;b->value^=a->value*17;return a->value+b->value;}
static __attribute__((noinline)) word fixture_recursive(struct object *a,unsigned n)
{if(!n)return a->value;a->value=a->value*3+n;return fixture_recursive(a,n-1)+n;}
word bridge_six(word a,word b,word c,word d,word e,word f){return fixture_six(a,b,c,d,e,f);}
word bridge_pointers(struct object *a,struct object *b,int n){return fixture_pointers(a,b,n);}
word bridge_recursive(struct object *a,unsigned n){return fixture_recursive(a,n);}
''')
    # O1 keeps the direct source-parameter bindings used by the native proof.
    run('fixture',['clang-18','-O1','-g','-fno-optimize-sibling-calls','-emit-llvm','-c',out/'fixture.c','-o',out/'fixture.bc'])
    report=json.loads(run('controls',[args.test_tool.resolve(),out/'fixture.bc',out/'before.bc',out/'unit-after.bc']))
    (out/'members').write_text('fixture_six\nfixture_pointers\nfixture_recursive\n')
    reservation=json.loads(run('reserve',[args.reservation_tool.resolve(),out/'before.bc',out/'members',out/'after.bc']))
    assert reservation['native_calling_conventions_restored']==3 and reservation['reserved']==3,reservation
    original=run('before-ir',['llvm-dis-18',out/'before.bc','-o','-']).decode()
    protected='\n'.join(line.replace(' !dbg ', ' section ".noinstr.text" !dbg ',1)
        if line.startswith('define ')and'@fixture_pointers('in line else line
        for line in original.splitlines())+'\n'
    (out/'protected.ll').write_text(protected)
    run('protected-assemble',['llvm-as-18',out/'protected.ll','-o',out/'protected.bc'])
    rollback=json.loads(run('protected-reserve',[args.reservation_tool.resolve(),out/'protected.bc',out/'members',out/'protected-after.bc']))
    refusal=next(row for row in rollback['functions']if row['function']=='fixture_pointers')
    assert refusal['status']=='native_entry_context' and not refusal['closed_calling_convention_restored'],refusal
    protected_ir=run('protected-ir',['llvm-dis-18',out/'protected-after.bc','-o','-']).decode()
    assert all('fastcc'in line for line in protected_ir.splitlines()
               if '@fixture_pointers('in line and (line.startswith('define ')or'call 'in line))
    report['controls']+=1
    (out/'driver.c').write_text('''
#include <stdio.h>
typedef unsigned long word;struct object {word value,guard;};
extern word bridge_six(word,word,word,word,word,word);
extern word bridge_pointers(struct object*,struct object*,int);
extern word bridge_recursive(struct object*,unsigned);
int main(void){for(word i=0;i<257;i++)for(int d=-16;d<=16;d++)for(unsigned alias=0;alias<2;alias++){
 struct object a={i,0x1234},b={i*7,0xabcd};word r=bridge_pointers(&a,alias?&a:&b,d);
 word s=bridge_six(i,(word)d,i*3,i+11,i^29,i*103);word t=bridge_recursive(&a,i%7);
 printf("%lu,%lu,%lu,%lu,%lu,%lu,%lu\\n",r,s,t,a.value,a.guard,b.value,b.guard);
}return 0;}
''')
    for arm in ['before','after']:
        run(arm+'-link',['clang-18','-O2',out/(arm+'.bc'),out/'driver.c','-o',out/arm])
    before=run('before-run',[out/'before']);after=run('after-run',[out/'after'])
    assert before==after;report['host_state_pairs']=len(before.splitlines())
    run('ipo',['opt-18','-passes=default<O2>,verify',out/'after.bc','-o',out/'ipo.bc'])
    # The initialized public reservation table prevents future argument/CC
    # specialization. The repeat pass cannot publish a second table.
    ir=run('ipo-ir',['llvm-dis-18',out/'ipo.bc','-o','-']).decode()
    definitions=[line for line in ir.splitlines()if line.startswith('define ')and'@fixture_'in line]
    assert len(definitions)==3 and all('fastcc'not in line for line in definitions),definitions
    for arm in ['before','after']:
        run(arm+'-verify',['opt-18','-passes=verify',out/(arm+'.bc'),'-disable-output'])
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))

if __name__=='__main__':main()
