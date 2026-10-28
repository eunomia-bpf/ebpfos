"""Native result predicates retain one call, arguments and complete state."""

import argparse

import json

from pathlib import Path

import subprocess

commands=[]

controls=[]

def run(argv):
    argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
    commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
    (out/'commands.json').write_text(json.dumps(commands))
    assert r.returncode==0,(argv,r.stderr[-2500:]);return r.stdout

source='''typedef unsigned long word;
static word anchor;
__attribute__((noinline)) word *original(word a,word b,word c,word d,word e,word f,word g,word *out) {
 *out=(*out*13)^(a+3*b+5*c+7*d+11*e+17*f+19*g);
 switch(a&3){case 0:return (word*)-4095L;case 1:return (word*)-1L;case 2:return 0;default:return &anchor;}
}
'''

call='original(a,a+1,a+2,a+3,a+4,a+5,a+6,out)'

root='word root(word a,word *out){word *value='+call+'; return (word)value>(word)-4096L;}\n'

def export(label,definition=None,body=None,accepted=False):
    (out/(label+'.def')).write_text(definition if definition is not None else (out/'native.def').read_text())
    result=out/(label+'.json')
    run([tool,'export',body or out/'native.bc',out/(label+'.def'),out/'profiles.json',
         out/(label+'.bc'),out/(label+'-fragment.def'),result])
    rows=json.loads(result.read_text());assert len(rows)==1 and (rows[0]['status']=='exported')==accepted,(label,rows)
    controls.append(label);return rows

import re

projected='NATIVE_FUNCTION(original, __ebpfos_native_packet_original, KF_DESTRUCTIVE | KF_RET_NULL)\n'


def main():
    global a, after, caller_inreg, contradictory, inreg, label, name, original_ir, out, output, p, profiles, rows, selected, stem, text, tool, unit, units, x
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--units',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    tool=a.tool.resolve()
    units=a.units.resolve()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    (out/'source.c').write_text(source+root)
    run(['clang-18','-O1','-g','-fno-inline','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    (out/'empty.def').write_text('')
    run([units,'--input',out/'source.bc','--out',out/'units','--native-set',out/'empty.def','--select-function','root'])
    unit=next((out/'units').glob('*.bc'))
    run([tool,'inventory',unit,out/'profiles.json'])
    profiles=json.loads((out/'profiles.json').read_text())
    assert len(profiles)==1 and profiles[0]['constant']==str(2**64-4096),profiles
    name=profiles[0]['source']
    controls.append('sole pointer-result comparison is inventoried')
    (out/'native.def').write_text('NATIVE_FUNCTION(original, original, KF_DESTRUCTIVE | KF_SLEEPABLE | KF_RET_NULL)\n')
    run(['llvm-extract-18','--func=original','--glob=anchor',out/'source.bc','-o',out/'native.bc'])
    rows=export('valid',accepted=True)
    assert rows[0]['flags']=='KF_DESTRUCTIVE | KF_SLEEPABLE'
    run(['llvm-diff-18',out/'native.bc',out/'valid.bc','original'])
    assert run([tool,'rewrite',unit,out/'valid-fragment.def',out/'rewritten.bc']).strip()=='1'
    run(['opt-18','-passes=verify',out/'rewritten.bc','-disable-output'])
    after=run(['llvm-dis-18',out/'rewritten.bc','-o','-'])
    assert '@original(' not in after and '@'+name+'(' in after
    assert 'inttoptr' not in '\n'.join(x for x in after.splitlines()if not x.startswith('!'))
    controls.append('registered scalar result replaces the exact comparison')
    assert run([tool,'rewrite',unit,out/'empty.def',out/'missing.bc']).strip()=='0'
    run(['llvm-diff-18',unit,out/'missing.bc','root'])
    controls.append('missing export keeps source call')
    (out/'wrong.def').write_text((out/'valid-fragment.def').read_text().replace(name,name+'wrong'))
    assert run([tool,'rewrite',unit,out/'wrong.def',out/'wrong.bc']).strip()=='0'
    controls.append('different comparison export keeps source call')
    original_ir=run(['llvm-dis-18',unit,'-o','-'])
    (out/'conflict.ll').write_text(original_ir+'\ndeclare i32 @'+name+'()\n')
    assert run([tool,'rewrite',out/'conflict.ll',out/'valid-fragment.def',out/'conflict.bc']).strip()=='0'
    controls.append('incompatible existing export declaration is retained')
    caller_inreg=re.sub(r'(@original\()i64',r'\1i64 inreg',original_ir)
    assert caller_inreg!=original_ir
    (out/'caller-inreg.ll').write_text(caller_inreg)
    run([tool,'inventory',out/'caller-inreg.ll',out/'caller-inreg.json'])
    assert json.loads((out/'caller-inreg.json').read_text())==[]
    controls.append('caller register ABI annotations are retained')
    for label,text in [
        ('pointer-dereference','return *value;'),
        ('pointer-escape','*(word**)out=value;return (word)value>(word)-4096L;'),
        ('integer-escape','return (word)value;'),
        ('different-comparisons','return ((word)value>(word)-4096L)+((word)value==(word)-1L);'),
        ('symbol-comparison','return value==&anchor;')]:
        (out/(label+'.c')).write_text(source+'word root(word a,word *out){word *value='+call+';'+text+'}\n')
        run(['clang-18','-O1','-g','-fno-inline','-emit-llvm','-c',out/(label+'.c'),'-o',out/(label+'.bc')])
        run([units,'--input',out/(label+'.bc'),'--out',out/label,'--native-set',out/'empty.def','--select-function','root'])
        selected=next((out/label).glob('*.bc'))
        run([tool,'inventory',selected,out/(label+'.json')])
        assert json.loads((out/(label+'.json')).read_text())==[],label
        controls.append(label)
    run([tool,'inventory',out/'source.bc',out/'defined.json'])
    assert json.loads((out/'defined.json').read_text())==[]
    controls.append('defined source callee is retained')
    export('parameter-contract',definition=(out/'native.def').read_text()+'NATIVE_ARG(original, 0, "arg:max:1")\n')
    export('lifetime-contract',definition='NATIVE_FUNCTION(original, original, KF_ACQUIRE)\n')
    export('missing-native-contract',definition='')
    export('flag-only-prior-packet',definition=projected,accepted=True)
    export('projected-parameter-contract',definition=projected+
           'NATIVE_ARG(__ebpfos_native_packet_original, 0, "arg:max:1")\n')
    text=run(['llvm-dis-18',out/'native.bc','-o','-'])
    inreg=re.sub(r'(@original\()i64',r'\1i64 inreg',text,count=1)
    assert inreg!=text
    (out/'inreg.ll').write_text(inreg)
    export('unsupported-inreg',body=out/'inreg.ll')
    contradictory=text.replace('!DILocalVariable(name: "a", arg: 1,','!DILocalVariable(name: "a", arg: 2,')
    assert contradictory!=text
    (out/'formal.ll').write_text(contradictory)
    export('contradictory-source-formal',body=out/'formal.ll')
    run(['llvm-link-18',out/'rewritten.bc',out/'valid.bc','-o',out/'candidate.bc'])
    run(['llvm-extract-18','--func=root',out/'source.bc','-o',out/'before.bc'])
    run(['llvm-link-18',out/'before.bc',out/'native.bc','-o',out/'original.bc'])
    for stem in ['candidate','original']:run(['llc-18','-filetype=obj',out/(stem+'.bc'),'-o',out/(stem+'.o')])
    (out/'driver.c').write_text('''#include <stdio.h>
typedef unsigned long word;extern word root(word,word*);
int main(void){word state=0x123456789abcdefUL;for(unsigned i=0;i<8192;i++){
state^=state<<13;state^=state>>7;state^=state<<17;word out=state^0x12345;
word result=root(state,&out);printf("%lu,%lu\\n",result,out);}return 0;}
''')
    for stem in ['candidate','original']:
        run(['clang-18','-O2','-static',out/'driver.c',out/(stem+'.o'),'-o',out/stem])
        output=run([out/stem]);(out/(stem+'.csv')).write_text(output)
    assert (out/'original.csv').read_bytes()==(out/'candidate.csv').read_bytes()
    (out/'controls.json').write_text(json.dumps(controls,indent=2))
    print(json.dumps(dict(controls=len(controls),return_state_pairs=8192,mismatches=0)))
