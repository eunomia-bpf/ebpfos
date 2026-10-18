#!/usr/bin/env python3
"""Host controls for whole-image scalar declarations; no admission claim."""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path

PREFIX='''struct nested { unsigned int count,pad; };
struct state { unsigned long value; unsigned int cells[2]; struct nested inner;
void *pointer; union {unsigned int bits; unsigned short half;} tag; unsigned char tail; };
struct owner { struct state *data; }; struct owner2 { struct owner *inner; };
struct erased { unsigned long address; }; struct state global; extern struct state external;
'''
FUNCTIONS='''void scalar(struct state *s,unsigned long x){s->value=x;}
void partial(struct state *s,unsigned long x){*(unsigned short *)&s->value=x;}
void array_constant(struct state *s,unsigned long x){s->cells[1]=x;}
void nested(struct state *s,unsigned long x){s->inner.count=x;}
void volatile_write(struct state *s,unsigned long x){*(volatile unsigned long *)&s->value=x;}
void atomic_write(struct state *s,unsigned long x){__atomic_fetch_add(&s->value,x,__ATOMIC_SEQ_CST);}
void compare_write(struct state *s,unsigned long x){__atomic_compare_exchange_n(&s->value,&x,7,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);}
void asm_xadd64(struct state *s,unsigned long x){asm volatile("lock xaddq %0,%1":"+r"(x),"+m"(s->value)::"memory","cc");}
void asm_xadd32(struct state *s,unsigned long x){unsigned y=x;asm volatile("lock xaddl %0,%1":"+r"(y),"+m"(s->inner.count)::"memory","cc");}
void asm_cmpxchg64(struct state *s,unsigned long x){unsigned long y=7;asm volatile("lock cmpxchgq %2,%1":"+a"(x),"+m"(s->value):"r"(y):"memory","cc");}
void asm_cmpxchg32(struct state *s,unsigned long x){unsigned y=x,z=7;asm volatile("lock cmpxchgl %2,%1":"+a"(y),"+m"(s->inner.count):"r"(z):"memory","cc");}
void asm_local_xadd64(struct state *s,unsigned long x){asm volatile("xaddq %0,%1":"+r"(x),"+m"(s->value)::"memory","cc");}
void asm_xadd64_extra(struct state *s,unsigned long x){asm volatile("lock xaddq %0,%1; mfence":"+r"(x),"+m"(s->value)::"memory","cc");}
void asm_xadd64_gs(struct state *s,unsigned long x){asm volatile("lock xaddq %0,%%gs:%1":"+r"(x),"+m"(s->value)::"memory","cc");}
void asm_xadd64_outside(struct state *s,unsigned long x){unsigned long *p=(void *)(s+1);asm volatile("lock xaddq %0,%1":"+r"(x),"+m"(*p)::"memory","cc");}
void pointer_write(struct state *s,unsigned long x){s->pointer=0;}
void union_write(struct state *s,unsigned long x){s->tag.bits=x;}
void padding_write(struct state *s,unsigned long x){((unsigned char *)s)[37]=x;}
void outside_write(struct state *s,unsigned long x){((unsigned char *)s)[sizeof(*s)]=x;}
void negative_write(struct state *s,unsigned long x){((unsigned char *)s)[-1]=x;}
void dynamic_write(struct state *s,unsigned long x){s->cells[x]=x;}
void wide_write(struct state *s,unsigned long x){*(unsigned long *)s->cells=x;}
void loaded_write(struct owner *o,unsigned long x){o->data->value=x;}
void two_hops(struct owner2 *o,unsigned long x){o->inner->data->value=x;}
void pointer_bits(struct state *s,unsigned long x){*(unsigned long *)&s->pointer=x;}
void erased_write(struct erased *o,unsigned long x){((struct state *)o->address)->value=x;}
void global_write(unsigned long x){global.value=x;}
void global_atomic(unsigned long x){__atomic_fetch_add(&global.value,x,__ATOMIC_RELAXED);}
void global_external(unsigned long x){external.value=x;}
void stack_write(unsigned long x){volatile unsigned long local;local=x;}
void signed_shape(struct state *s,unsigned long x){s->value=x;}
'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def command(label,argv):
        result=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
        (out/(label+'.log')).write_text(result.stdout+result.stderr)
        result.check_returncode()
    # The BPF reference supplies record layouts and function prototypes;
    # x86 register constraints belong only to the analyzed source IR.
    reference='\n'.join(line.split('{',1)[0]+'{s->value=x;}'
        if line.startswith('void asm_') else line for line in FUNCTIONS.splitlines())
    (out/'reference.c').write_text(PREFIX+reference)
    source=FUNCTIONS.replace('void signed_shape(struct state *s,unsigned long x)',
                             'void signed_shape(struct state *s,unsigned int x)')
    source+='void missing(struct state *s,unsigned long x){s->value=x;}\n'
    (out/'source.c').write_text(PREFIX+source)
    command('btf',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
    command('ir',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    before=hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()
    def analyze(prefix,btf=None):
        command(prefix,[args.tool.resolve(),'--input',out/'source.bc','--btf',btf or out/'reference.o',
                       '--table',out/(prefix+'-table.tsv'),'--report',out/(prefix+'-writes.tsv'),
                       '--load-table',out/(prefix+'-load.tsv')])
        rows=list(csv.DictReader((out/(prefix+'-writes.tsv')).read_text().splitlines(),delimiter='\t'))
        table=list(csv.DictReader((out/(prefix+'-table.tsv')).read_text().splitlines(),delimiter='\t'))
        return rows,table
    rows,table=analyze('fields')
    loading=list(csv.DictReader((out/'fields-load.tsv').open(),delimiter='\t'))
    assert {r['function'] for r in loading}=={r['function'] for r in table} | {
        'pointer_write','pointer_bits','global_write','global_atomic','dynamic_write','union_write','wide_write'},loading
    def same_scalar_bytes(actual,expected):
        assert set(expected)<=set(actual)
        covered=lambda spans:{byte for offset,size in spans for byte in range(offset,offset+size)}
        assert covered(actual)==covered(expected),(actual,expected)
    def spans(name):
        return [(int(r['offset']),int(r['size']))for r in loading if r['function']==name]
    same_scalar_bytes(spans('union_write'),[(32,4)])
    same_scalar_bytes(spans('wide_write'),[(8,8)])
    for name in ('pointer_write','pointer_bits'):
        assert [(r['offset'],r['size']) for r in loading if r['function']==name]==[('24','8')]
    same_scalar_bytes(spans('dynamic_write'),[(8,4),(12,4)])
    # Linux can retain its explicit source range test without LLVM's inbounds
    # flag. Authority still covers only valid array elements; no new guard.
    command('plain-geps-dis',['llvm-dis-18',out/'source.bc','-o',out/'plain-geps.ll'])
    (out/'plain-geps.ll').write_text((out/'plain-geps.ll').read_text().replace('getelementptr inbounds','getelementptr'))
    command('plain-geps-as',['llvm-as-18',out/'plain-geps.ll','-o',out/'plain-geps.bc'])
    command('plain-geps-fields',[args.tool.resolve(),'--input',out/'plain-geps.bc','--btf',out/'reference.o',
        '--table',out/'plain-geps-table.tsv','--report',out/'plain-geps-sites.tsv','--load-table',out/'plain-geps-load.tsv'])
    plain=list(csv.DictReader((out/'plain-geps-load.tsv').open(),delimiter='\t'))
    assert loading==plain
    byname={}
    for row in rows:byname.setdefault(row['function'],[]).append(row)
    wanted={'scalar':('0','8','value'),'partial':('0','2','value'),
            'array_constant':('12','4','cells[1]'),'nested':('16','4','inner.count'),
            'volatile_write':('0','8','value'),'atomic_write':('0','8','value'),
            'compare_write':('0','8','value'),'loaded_write':('0','8','value'),'two_hops':('0','8','value'),
            'signed_shape':('0','8','value'),'missing':('0','8','value')}
    wanted.update({name:('0','8','value') for name in ('asm_xadd64','asm_cmpxchg64','asm_local_xadd64')})
    wanted.update({name:('16','4','inner.count') for name in ('asm_xadd32','asm_cmpxchg32')})
    # Source record writes remain valid with a narrower scalar formal or
    # no native FUNC. Native entry ABI compatibility is checked separately.
    assert {row['function'] for row in table}==set(wanted),table
    for name,expected in wanted.items():
        if expected is None:continue
        fields=[r for r in byname[name] if r['status']=='field']
        assert len(fields)==1,(name,fields)
        row=fields[0]
        assert tuple(row[k] for k in ('offset','size','field_or_reason'))==expected,(name,row)
        assert int(row['btf_id'])>0 and row['type']=='state' and row['argument']=='0',row
        assert row['atomic']==str(int(name in ('atomic_write','compare_write','asm_xadd64','asm_xadd32','asm_cmpxchg64','asm_cmpxchg32'))),row
        assert row['volatile']==str(int(name=='volatile_write' or name.startswith('asm_'))),row
    assert not any(r['function'] in ('asm_xadd64_extra','asm_xadd64_gs') for r in loading)
    assert not any(r['function']=='asm_xadd64_outside' for r in loading)
    for name,reason in {'pointer_write':'non_scalar_or_intrinsic','union_write':'union',
                       'padding_write':'padding_or_crosses_member','outside_write':'outside_type',
                       'negative_write':'negative_offset','dynamic_write':'dynamic_offset',
                       'wide_write':'crosses_element','pointer_bits':'pointer_field','erased_write':'unproved_instruction_pointer',
                       'global_external':'missing_or_external_global'}.items():
        assert byname[name][0]['status']=='unresolved' and byname[name][0]['field_or_reason']==reason,(name,byname[name])
    for name in ('global_write','global_atomic'):
        assert byname[name][0]['status']=='global' and byname[name][0]['field_or_reason']=='value',byname[name]
    assert byname['stack_write'][0]['status']=='stack',byname['stack_write']
    repeated,repeated_table=analyze('repeat')
    assert repeated==rows and repeated_table==table
    assert hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()==before
    # A same-size incompatible global layout must not select the BTF VAR.
    (out/'wrong-global.c').write_text(PREFIX.replace('struct state global;',
        'struct different {unsigned int words[10];}; struct different global;')+
        'void global_write(unsigned long x){global.words[0]=x;}\n')
    command('wrong-global-ir',['clang-18','-O1','-g','-emit-llvm','-c',out/'wrong-global.c','-o',out/'wrong-global.bc'])
    command('wrong-global',[args.tool.resolve(),'--input',out/'wrong-global.bc','--btf',out/'reference.o',
        '--table',out/'wrong-table.tsv','--report',out/'wrong-writes.tsv'])
    wrong=list(csv.DictReader((out/'wrong-writes.tsv').read_text().splitlines(),delimiter='\t'))
    assert len(wrong)==1 and wrong[0]['status']=='unresolved' and wrong[0]['field_or_reason']=='missing_or_external_global',wrong
    # Optimized native VAR removal must not erase a complete source storage
    # declaration. Same-size shapes alone, erased pointers and declarations
    # still supply no authority. These are analysis controls, not contracts.
    extra='''struct owner fresh_owner;
void fresh_loaded(unsigned long x){fresh_owner.data->value=x;}
void fresh_null(void){fresh_owner.data=0;}
'''
    variants={
        'missing-var':(PREFIX+extra,True,True),
        'renamed-field':(PREFIX.replace('struct state *data;', 'struct state *renamed;')+
            extra.replace('.data','.renamed'),True,False),
        'erased-pointee':(PREFIX.replace('struct state *data;', 'unsigned long data;')+
            extra.replace('fresh_owner.data->','((struct state *)fresh_owner.data)->'),True,False),
        'external-root':(PREFIX+extra.replace('struct owner fresh_owner;',
            'extern struct owner fresh_owner;'),True,False),
        'missing-debug':(PREFIX+extra,False,False),
    }
    for label,(code,debug,accepted) in variants.items():
        (out/(label+'.c')).write_text(code)
        command(label+'-ir',['clang-18','-O1',*(['-g'] if debug else []),'-emit-llvm','-c',
            out/(label+'.c'),'-o',out/(label+'.bc')])
        command(label,[args.tool.resolve(),'--input',out/(label+'.bc'),'--btf',out/'reference.o',
            '--table',out/(label+'-table.tsv'),'--report',out/(label+'-writes.tsv'),
            '--load-table',out/(label+'-load.tsv'),'--pointer-table',out/(label+'-pointer.tsv'),
            '--nullability',out/(label+'-nullability.tsv')])
        grants=list(csv.DictReader((out/(label+'-load.tsv')).open(),delimiter='\t'))
        assert bool(grants)==accepted,(label,grants)
        if accepted:
            assert {r['function']for r in grants}=={'fresh_loaded','fresh_null'},grants
            same_scalar_bytes([(int(r['offset']),int(r['size']))for r in grants
                               if r['function']=='fresh_loaded'],[(0,8)])
            assert [(r['offset'],r['size'])for r in grants
                    if r['function']=='fresh_null']==[('0','8')]
            facts=list(csv.DictReader((out/(label+'-nullability.tsv')).open(),delimiter='\t'))
            facts=[r for r in facts if r['type']=='owner']
            assert len(facts)==1 and facts[0]['initializers']=='1' and facts[0]['nulls']=='2'
            assert facts[0]['effective_nullable']=='1' and facts[0]['candidate_nonnull']=='0'
    # A missing native VAR for a pointer cell must retain its fully described
    # pointee, independently of the cell's initial value. Unsupported or
    # conflicting declarations cannot gain another record's fields.
    pointer_cell='''struct state *fresh_pointer=&global;
void fresh_loaded(unsigned long x){fresh_pointer->value=x;}
'''
    pointer_variants={
        'pointer-cell':(PREFIX+pointer_cell,True,True),
        'pointer-no-debug':(PREFIX+pointer_cell,False,False),
        'pointer-external':(PREFIX+pointer_cell.replace('struct state *fresh_pointer=&global;',
            'extern struct state *fresh_pointer;'),True,False),
        'pointer-renamed':((PREFIX+pointer_cell).replace('unsigned long value;',
            'unsigned long renamed;').replace('->value','->renamed'),True,False),
        'pointer-overlay':(PREFIX.replace('unsigned long value;', 'void *value;')+
            pointer_cell.replace('fresh_pointer->value=x','*(unsigned long *)&fresh_pointer->value=x'),True,False),
        'pointer-forward':('struct state; struct state *fresh_pointer;\n'
            'void fresh_loaded(unsigned long x){*(unsigned long *)fresh_pointer=x;}\n',True,False),
    }
    for label,(code,debug,accepted) in pointer_variants.items():
        (out/(label+'.c')).write_text(code)
        command(label+'-ir',['clang-18','-O1',*(['-g'] if debug else []),'-emit-llvm','-c',
            out/(label+'.c'),'-o',out/(label+'.bc')])
        before=hashlib.sha256((out/(label+'.bc')).read_bytes()).hexdigest()
        command(label,[args.tool.resolve(),'--input',out/(label+'.bc'),'--btf',out/'reference.o',
            '--table',out/(label+'-table.tsv'),'--report',out/(label+'-writes.tsv'),
            '--load-table',out/(label+'-load.tsv')])
        grants=list(csv.DictReader((out/(label+'-load.tsv')).open(),delimiter='\t'))
        assert bool(grants)==accepted,(label,grants)
        if accepted:
            assert {r['function']for r in grants}=={'fresh_loaded'},grants
            same_scalar_bytes([(int(r['offset']),int(r['size']))for r in grants],[(0,8)])
        assert hashlib.sha256((out/(label+'.bc')).read_bytes()).hexdigest()==before
    summary={'controls':44,'field_declarations':len(table),'source_unchanged':True,
             'deterministic':True,'stock_admission_claim':False}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))

if __name__=='__main__':main()
