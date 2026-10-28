"""Full-word proof controls for the narrow search and shared scalar result."""

from pathlib import Path

import argparse,subprocess,json,gzip,os

HERE=Path(__file__).resolve().parent

body='''
 %lo=and i64 %word,15
 %c4=icmp eq i64 %lo,0
 %shift4=lshr i64 %word,4
 %word4=select i1 %c4,i64 %shift4,i64 %word
 %lo2=and i64 %word4,3
 %c2=icmp eq i64 %lo2,0
 %bit4=select i1 %c4,i64 4,i64 0
 %bits42=or i64 %bit4,2
 %bits=select i1 %c2,i64 %bits42,i64 %bit4
 %shift2=lshr i64 %word4,2
 %word2=select i1 %c2,i64 %shift2,i64 %word4
 %last=and i64 %word2,1
 %raw=or i64 %last,%bits
 %index=xor i64 %raw,1
'''

source='''!ebpfos.koperation.bindings=!{!0}
!0=!{!"tzcnt64",i32 42}
'''

rows=[]

os.environ['P_X86_KOP_TZCNT64_BTF_ID']='123'


def main():
    global a, args, changed, extra, ir, mode, name, out, p, part, q, result, section, source, text, want
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out
    out.mkdir(exist_ok=True,parents=True)
    for name,extra,result in [('index','','%index'),('next','%next=add i64 %index,1','%next'),('plus_two','%next=add i64 %index,2','%next'),('upper_dependent','%upper=lshr i64 %word,7\n %different=add i64 %index,%upper','%different'),('wrong_bit','','%index')]:
     part=body.replace('xor i64 %raw,1','xor i64 %raw,3') if name=='wrong_bit' else body
     source+='define i64 @'+name+'(i64 %word) nounwind willreturn memory(none) {\n'+part+extra+'\n ret i64 '+result+'\n}\n'
    (out/'input.ll').write_text(source)
    for mode,text in [('bound',source),('missing',source.replace('!{!0}','!{}'))]:
     (out/(mode+'.ll')).write_text(text);args=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-share-scalar-calls,verify',str(out/(mode+'.ll')),'-o',str(out/(mode+'.bc'))];q=subprocess.run(args,capture_output=True,text=True);(out/(mode+'.log.gz')).write_bytes(gzip.compress((q.stdout+q.stderr).encode()));q.check_returncode();ir=subprocess.check_output(['llvm-dis-18',out/(mode+'.bc'),'-o','-'],text=True)
     for name in ['index','next','plus_two','upper_dependent','wrong_bit']:
      section=ir[ir.index('define i64 @'+name):];section=section[:section.index('\n}')];changed='!ebpfos.koperation.func' in section;want=mode=='bound' and name in ['index','next'];assert changed==want,(mode,name,section);rows.append(dict(mode=mode,function=name,changed=changed,expected=want))
    q=subprocess.run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-share-scalar-calls,verify',out/'missing.ll','-o',out/'missing-env.bc'],capture_output=True)
    q.check_returncode()
    ir=subprocess.check_output(['llvm-dis-18',out/'missing-env.bc','-o','-'],text=True)
    assert 'ebpfos.koperation.func' not in ir
    (out/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
    print(json.dumps(dict(controls=len(rows)+1,whole_word_proof_cases_per_positive=128,upper_bits_unconstrained=True)))
