from tests.compiler.ir import scalar_subspans
"""Destination layout from typed r0 producers, never pointer or lifetime proof."""

import argparse,csv,hashlib,json,subprocess,sys

from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))

from test_abi_frame_types import btf_types

def run(n,args):
 r=subprocess.run(list(map(str,args)),capture_output=True);(a.out/(n+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode();return r.stdout

ref='struct node { struct node *next; unsigned count; }; struct node *producer(void){return 0;} unsigned long scalar(void){return 0;}\n'

cases=[]


def main():
    global a, aggregate, arguments, bits, constraints, digest, effect, extra, facts, fields, i, n, name, offset, out, p, path, producer, ptr, r, root, scalar, space, store, t, tag, target, text, types, yes
    p=argparse.ArgumentParser()
    for n in ['tool','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'reference.c').write_text(ref)
    run('reference',['clang-18','-target','bpf','-O0','-g','-c',a.out/'reference.c','-o',a.out/'reference.o'])
    types=btf_types(a.out/'reference.o')
    ptr=next(i for i,t in types.items() if t['kind']==12 and t['name']=='producer')
    scalar=next(i for i,t in types.items() if t['kind']==12 and t['name']=='scalar')
    root=next(i for i,t in types.items() if t['kind']==4 and t['name']=='node')
    for name in ['scalar_r0','aggregate_r0','wrong_slot','missing_tag','scalar_return','not_sideeffect','ordinary_call','narrow','arithmetic','wrong_arguments','pointer_null','partial_pointer','outside','negative','address_space']:
     aggregate=name in ['aggregate_r0','wrong_slot'];bits=32 if name=='narrow' else 64
     if name=='ordinary_call':producer='%word = call i64 @ordinary()';tag=True
     elif aggregate:
      producer='%outputs = call {i64,i64} asm sideeffect "", "={r0},={r1},~{memory}"()'+', !ebpfos.koperation.func !0\n %word = extractvalue {i64,i64} %outputs, '+('1' if name=='wrong_slot' else '0');tag=False
     else:
      extra=',i64' if name=='wrong_arguments' else ''
      arguments='i64 0' if name=='wrong_arguments' else ''
      constraints='={r0},r,~{memory}' if name=='wrong_arguments' else '={r0},~{memory}'
      effect='' if name=='not_sideeffect' else ' sideeffect'
      producer=f'%word = call i{bits} asm{effect} "", "{constraints}"({arguments})';tag=name!='missing_tag'
     if tag:producer+=', !ebpfos.koperation.func !0'
     target='%word'
     if name=='arithmetic':producer+='\n %adjusted = add i64 %word, 8';target='%adjusted'
     space=' addrspace(1)' if name=='address_space' else ''
     offset=16 if name=='outside' else -4 if name=='negative' else 0 if name in ['pointer_null','partial_pointer'] else 8
     store='store ptr null, ptr %field' if name=='pointer_null' else f'store i32 1, ptr{space} %field'
     text=f'''target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
    declare i64 @ordinary()
    define void @control() {{
     {producer}
     %pointer = inttoptr i{bits} {target} to ptr{space}
     %field = getelementptr i8, ptr{space} %pointer, i64 {offset}
     {store}
     ret void
    }}
    !0 = !{{i32 {scalar if name=='scalar_return' else ptr}}}
    '''
     path=a.out/(name+'.ll');path.write_text(text);digest=hashlib.sha256(path.read_bytes()).hexdigest()
     out=a.out/name;out.mkdir(exist_ok=True)
     run(name,[a.tool,'--input',path,'--btf',a.out/'reference.o','--table',out/'scalar','--load-table',out/'fields','--report',out/'sites','--pointer-table',out/'pointers','--nullability',out/'facts'])
     fields=list(csv.DictReader((out/'fields').open(),delimiter='\t'));yes=name in ['scalar_r0','aggregate_r0','pointer_null']
     assert bool(fields)==yes,(name,fields)
     if yes:assert {(int(r['btf_id']),int(r['offset']),int(r['size'])) for r in fields}=={(root,at,size) for at,size in ({(offset,8)} if name=='pointer_null' else scalar_subspans({(offset,4)}))},(name,fields)
     facts=list(csv.DictReader((out/'facts').open(),delimiter='\t'))
     assert all(r['effective_nullable']=='1' for r in facts),(name,facts)
     if name=='pointer_null':assert len(facts)==1 and facts[0]['nulls']=='1',facts
     assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,name
     cases.append({'case':name,'field_identified':yes,'source_unchanged':True,'read_promotions':0})
    (a.out/'summary.json').write_text(json.dumps(cases))
    print('INSTRUCTION_WRITERS_HOST cases='+str(len(cases)))
