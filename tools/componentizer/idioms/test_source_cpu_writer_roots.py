"""Segmented writer roots need source CPU-template evidence, not record type."""

import argparse,csv,hashlib,json,subprocess

from pathlib import Path

commands=[]

def run(label,argv):
    q=subprocess.run(list(map(str,argv)),capture_output=True)
    commands.append(dict(label=label,argv=list(map(str,argv)),rc=q.returncode))
    (out/(label+'.log')).write_bytes(q.stdout+q.stderr)
    (out/'commands.json').write_text(json.dumps(commands));q.check_returncode()

common='''struct state {unsigned long value;struct state *next;};
struct state cpu_global __attribute__((section(".data..percpu")));
struct cpu_table {struct state slots[2];};struct cpu_table cpu_array __attribute__((section(".data..percpu")));
struct state ordinary_global;
struct state *loaded;
struct state __attribute__((btf_type_tag("percpu"))) *cpu_loaded;
struct holder {struct state __attribute__((btf_type_tag("percpu"))) *cpu;struct state *plain;struct state __attribute__((btf_type_tag("percpu"))) **deep;};struct holder holder;
'''

signature='void write_NAME(struct state *p,struct state *q,unsigned long x)'

cases={
    'cpu_global':('asm volatile("movq $7,%%gs:%0":"=m"(cpu_global.value));',True),
    'cpu_member':('asm volatile("movq %1,%%gs:%0":"=m"(cpu_global.next):"r"(q));',True),
    'cpu_array':('asm volatile("movq $7,%%gs:%0":"=m"(cpu_array.slots[1].value));',True),
    'cpu_masked_index':('asm volatile("movq $7,%%gs:%0":"=m"(cpu_array.slots[x&1].value));',True),
    'ordinary_formal':('asm volatile("movq $7,%0":"=m"(p->value));',True),
    'ordinary_global':('asm volatile("movq $7,%0":"=m"(ordinary_global.value));',True),
    'ordinary_loaded':('asm volatile("movq $7,%0":"=m"(loaded->value));',True),
    'gs_formal':('asm volatile("movq $7,%%gs:%0":"=m"(p->value));',False),
    'gs_plain_global':('asm volatile("movq $7,%%gs:%0":"=m"(ordinary_global.value));',False),
    'gs_loaded':('asm volatile("movq $7,%%gs:%0":"=m"(loaded->value));',False),
    'gs_cpu_loaded':('asm volatile("movq $7,%%gs:%0":"=m"(cpu_loaded->value));',True),
    'gs_cpu_field':('asm volatile("movq $7,%%gs:%0":"=m"(holder.cpu->value));',True),
    'gs_plain_field':('asm volatile("movq $7,%%gs:%0":"=m"(holder.plain->value));',False),
    'gs_deep_field':('asm volatile("movq $7,%%gs:%0":"=m"(((struct state *)holder.deep)->value));',False),
    'gs_qualified_formal':('asm volatile("movq $7,%%gs:%0":"=m"(p->value));',True),
    'gs_deep_formal':('asm volatile("movq $7,%%gs:%0":"=m"(((struct state *)p)->value));',False),
    'gs_numeric':('asm volatile("movq $7,%%gs:%0":"=m"(((struct state *)x)->value));',False),
    'gs_selected':('struct state *s=x ? &cpu_global : &ordinary_global;asm volatile("movq $7,%%gs:%0":"=m"(s->value));',False),
    'gs_past_template':('asm volatile("movq $7,%%gs:%0":"=m"(cpu_array.slots[2].value));',False),
    'gs_unbounded':('asm volatile("movq $7,%%gs:%0":"=m"(cpu_array.slots[x].value));',True),
}

def declaration(name):
    text=signature.replace('NAME',name)
    if name in ('gs_qualified_formal','gs_deep_formal'):
        text=text.replace('struct state *p','struct state __attribute__((btf_type_tag("percpu"))) '+('**p'if name=='gs_deep_formal'else'*p'))
    return text

def rows(name):return list(csv.DictReader((out/name).open(),delimiter='\t'))

result=[]


def main():
    global _, a, after, arm, before, body, expected, f, identity, n, name, out, p, r, reference, source, suffix, tool, unknown, w
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('tool','baseline','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    source=common+'\n'.join(declaration(name)+'{'+body+'}'for name,(body,_)in cases.items())
    reference=common+'\n'.join(declaration(name)+'{((struct state *)p)->value=x;}'for name in cases)
    (out/'source.c').write_text(source)
    (out/'reference.c').write_text(reference)
    run('source',['clang-18','-g','-O1','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    run('btf',['clang-18','-g','-O1','-target','bpf','-c',out/'reference.c','-o',out/'reference.o'])
    identity=hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()
    for arm,tool in [('before',a.baseline),('after',a.tool),('repeat',a.tool)]:
        run(arm,[tool.resolve(),'--input',out/'source.bc','--btf',out/'reference.o',
            '--table',out/(arm+'.scalar'),'--report',out/(arm+'.sites'),'--load-table',out/(arm+'.load'),
            '--pointer-table',out/(arm+'.pointers'),'--nullability',out/(arm+'.nulls')])
    for name,(_,expected)in cases.items():
        before=[r for r in rows('before.load')if r['function']=='write_'+name]
        after=[r for r in rows('after.load')if r['function']=='write_'+name]
        assert bool(after)==expected,(name,after)
        if expected:
            assert before==after,(name,before,after)
        result.append(dict(case=name,before_destinations=len(before),after_destinations=len(after),expected=int(expected),passed=1))
    for suffix in ['scalar','sites','load','pointers','nulls']:
        assert (out/('after.'+suffix)).read_bytes()==(out/('repeat.'+suffix)).read_bytes()
    assert hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()==identity
    assert all(r['effective_nullable']=='1'for r in rows('after.nulls'))
    unknown=rows('after.nulls.hints.tsv.writers.tsv.unknown.tsv')
    assert not any(r['function']=='write_gs_unbounded'for r in rows('after.nulls.hints.tsv.writers.tsv'))
    for name in ['gs_formal','gs_plain_global','gs_loaded','gs_plain_field','gs_deep_field','gs_deep_formal','gs_numeric','gs_selected','gs_past_template','gs_unbounded']:
        assert any(r['function']=='write_'+name and r['count_domain']=='all_fields'for r in unknown),(name,unknown)
    with(out/'checks.csv').open('w',newline='')as f:
        w=csv.DictWriter(f,list(result[0]),lineterminator='\n');w.writeheader();w.writerows(result)
    print(f'SOURCE_CPU_WRITER_ROOT_CONTROLS {len(result)} errors=0 source_unchanged=1 read_promotions=0')
