"""Paired writer evidence for exact pointer words; no execution/read claim."""

import argparse

import csv


from pathlib import Path


commands=[]

from functools import partial
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
run = partial(run_logged, commands=commands, compress=False, indent=None, log_first=True, record_at='log')

source='''struct node { struct node *next; unsigned count; };
void word_store(struct node *n,struct node *v,struct node *w,unsigned c){n->next=v;}
'''

guard='''%ok=icmp ne ptr %v,null
 br i1 %ok,label %yes,label %done
yes:
'''

both='''%ok=icmp ne ptr %v,null
 %other=icmp ne ptr %w,null
 %both=and i1 %ok,%other
 br i1 %both,label %yes,label %done
yes:
'''

store='store i64 %word,ptr %n\n br label %done\ndone: ret void'

cast='%bits=ptrtoint ptr %v to i64\n'

cases=[
 ('exact',cast+'%word=select i1 true,i64 %bits,i64 %bits\n',guard,True,True),
 ('unchecked',cast+'%word=select i1 true,i64 %bits,i64 %bits\n','',True,False),
 ('selected',cast+'%b=ptrtoint ptr %w to i64\n%choice=icmp ne i32 %c,0\n%word=select i1 %choice,i64 %bits,i64 %b\n',both,True,True),
 ('selected_unchecked',cast+'%b=ptrtoint ptr %w to i64\n%choice=icmp ne i32 %c,0\n%word=select i1 %choice,i64 %bits,i64 %b\n',guard,True,False),
 ('selected_null',cast+'%choice=icmp ne i32 %c,0\n%word=select i1 %choice,i64 %bits,i64 0\n',guard,True,False),
 ('selected_integer',cast+'%choice=icmp ne i32 %c,0\n%word=select i1 %choice,i64 %bits,i64 7\n',guard,False,False),
 ('truncated','%small=ptrtoint ptr %v to i32\n%word=zext i32 %small to i64\n',guard,False,False),
 ('wide','%large=ptrtoint ptr %v to i128\n%word=trunc i128 %large to i64\n',guard,False,False),
 ('added',cast+'%word=add i64 %bits,1\n',guard,False,False),
 ('masked',cast+'%word=and i64 %bits,-2\n',guard,False,False),
 ('tagged',cast+'%word=or i64 %bits,1\n',guard,False,False),
 ('xor_zero',cast+'%word=xor i64 %bits,0\n',guard,False,False),
 ('frozen',cast+'%word=freeze i64 %bits\n',guard,False,False),
 ('frozen_poison','%word=freeze i64 poison\n',guard,False,False),
 ('poison','%word=select i1 true,i64 poison,i64 poison\n',guard,False,False),
 ('undef','%word=select i1 true,i64 undef,i64 undef\n',guard,False,False),
 ('reload','%word=load i64,ptr %v\n',guard,False,False),
 ('integer_origin','%bad=inttoptr i64 7 to ptr\n%word=ptrtoint ptr %bad to i64\n',guard,False,False),
 ('other_space','%foreign=addrspacecast ptr %v to ptr addrspace(1)\n%word=ptrtoint ptr addrspace(1) %foreign to i64\n',guard,False,False),
 ('phi',cast+'br label %loop\nloop:\n%word=phi i64 [%bits,%yes],[%word,%loop]\n%again=icmp ne i32 %c,0\nbr i1 %again,label %loop,label %write\nwrite:\n',guard,True,True),
 ('separate_cycle',cast+'''br label %join
dead:
 %cycle=phi i64 [%cycle,%dead]
 br i1 true,label %dead,label %join
join:
 %word=phi i64 [%bits,%yes],[%cycle,%dead]
''',guard,False,False),
]

rows=[]



def constructor_controls(tool, out):
    """Returned layout evidence stays separate from object/writer closure."""
    out.mkdir(parents=True, exist_ok=True)
    source = out/'constructors.c'
    source.write_text("""struct __attribute__((aligned(8), btf_decl_tag("bpf:abi-align:8"))) stored { unsigned value; };
struct stored seed = {7};
union overlay { unsigned value; void *pointer; };
union overlay seed_overlay = {.value=7};
struct bits { unsigned value:3; };
struct bits seed_bits = {3};
extern void *allocate(void);
extern void *allocate_second(void);
extern struct stored *alternate;
struct stored *made_error(unsigned n) {
 if(n>32) return (void *)-22L;
 struct stored *p=allocate(); if(!p) return (void *)-12L;
 p->value=n; return p;
}
struct stored *made_null(unsigned n) {
 if(n>32) return 0;
 struct stored *p=allocate(); if(!p) return 0;
 p->value=n; return p;
}
struct stored *made_two(unsigned n, unsigned choose) {
 if(n>32) return (void *)-22L;
 struct stored *p=allocate(), *q=allocate();
 if(!p || !q) return (void *)-12L;
 p->value=n; q->value=n; return choose ? p : q;
}
struct stored *made_loaded(unsigned n, unsigned choose) {
 if(n>32) return (void *)-22L;
 struct stored *p=allocate(); if(!p) return (void *)-12L;
 p->value=n; return choose ? p : alternate;
}
struct stored *made_integer_only(unsigned n) {
 if(n>32) return (void *)-22L;
 struct stored *p=allocate(); if(!p) return (void *)-12L;
 p->value=n; return (void *)-22L;
}
struct stored *made_unreturned(unsigned n) {
 if(n>32) return (void *)-22L;
 struct stored *p=allocate(), *q=allocate();
 if(!p || !q) return (void *)-12L;
 p->value=n; q->value=n; return p;
}
struct stored *made_joined(unsigned n, unsigned choose) {
 if(n>32) return (void *)-22L;
 struct stored *p=choose ? allocate() : allocate_second();
 if(!p) return (void *)-12L;
 p->value=n; return p;
}
""")
    unit, image = out/'constructors.bc', out/'constructors.o'
    common = ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-delete-null-pointer-checks']
    run([*common, '-emit-llvm', '-c', source, '-o', unit], out/'frontend.log',
        record=out/'commands.json', label='constructor-source')
    # Deliberately omit the constructors' FUNC records: the real private
    # constructor also needs its source return layout without a Native FUNC.
    anchor = out/'types.c'
    anchor.write_text('struct __attribute__((aligned(8), btf_decl_tag("bpf:abi-align:8"))) stored { unsigned value; };\n'
                      'struct stored seed = {7};\n'
                      'union overlay { unsigned value; void *pointer; };\n'
                      'union overlay seed_overlay = {.value=7};\n'
                      'struct bits { unsigned value:3; };\nstruct bits seed_bits = {3};\n'
                      'void type_anchor(struct stored *p) { p->value=0; }\n')
    run([*common, '-c', anchor, '-o', image], out/'btf.log',
        record=out/'commands.json', label='constructor-types')
    before = unit.read_bytes()
    run([tool.resolve(), '--input', unit, '--btf', image,
         '--table', out/'writes.tsv', '--report', out/'report.tsv',
         '--pointer-table', out/'pointer-writes.tsv', '--nullability', out/'nullability.tsv',
         '--field-hints', out/'hints.tsv', '--writer-bounds', out/'bounds.tsv',
         '--writer-effects', out/'effects.tsv', '--return-layouts', out/'return-layouts.tsv'], out/'analysis.log',
         record=out/'commands.json', label='constructor-layouts')
    reports = list(csv.DictReader((out/'report.tsv').open(), delimiter='\t'))
    layouts = list(csv.DictReader((out/'return-layouts.tsv').open(), delimiter='\t'))
    assert layouts and all(row['return_storage']==row['btf_id'] and
                           row['object_layout']=='1' for row in layouts), layouts
    for name, expected in [('made_error', True), ('made_null', True),
                           ('made_two', True), ('made_loaded', False),
                           ('made_integer_only', False), ('made_unreturned', True),
                           ('made_joined', False)]:
        bound = any(row['function']==name and row['origin']=='returned_object_layout'
                    for row in reports)
        assert bound == expected, (name, expected, reports)
    # Distinct returned call roots keep separate writes; an unreturned call
    # gains no nominal root merely because another allocation is returned.
    for name, count in [('made_two', 2), ('made_unreturned', 1)]:
        assert sum(row['function']==name and row['origin']=='returned_object_layout'
                   for row in reports) == count, (name, reports)
    bounds = list(csv.DictReader((out/'bounds.tsv').open(), delimiter='\t'))
    # The direct pointer report retains an unresolved PHI. The all-writer
    # inventory separately retains each independently described destination,
    # without turning their union into a direct pointer capability.
    for name in ('made_error', 'made_null', 'made_joined'):
        assert any(row['function']==name and row['maximum']=='32' and
                   row['evidence']=='source_branch' for row in bounds), (name, bounds)
    assert all(row['read_promotion']=='0' for row in bounds), bounds
    assert sum(row['function']=='made_joined' and row['evidence']=='source_branch'
               for row in bounds)==1, bounds
    fields = list(csv.DictReader((out/'bounds.tsv.fields.tsv').open(), delimiter='\t'))
    assert fields and all(row['writer_graph_closed']=='0' and
                          row['read_promotion']=='0' for row in fields), fields
    assert '\tunsigned_max\t' not in (out/'hints.tsv').read_text()
    unknown_writers = list(csv.DictReader((out/'bounds.tsv.unknown.tsv').open(), delimiter='\t'))
    assert not any(row['function']=='seed' and
                   row['reason']=='partial_or_unbound_scalar_initializer'
                   for row in unknown_writers), unknown_writers
    assert any(row['function']=='@seed' and row['maximum']=='7' and
               row['evidence']=='integer_initializer' for row in bounds), bounds
    for name, reason in [('seed_overlay', 'unbound_initializer_type'),
                         ('seed_bits', 'partial_or_unbound_scalar_initializer')]:
        assert any(row['function']==name and row['reason']==reason
                   for row in unknown_writers), (name, unknown_writers)
    effects = list(csv.DictReader((out/'effects.tsv').open(), delimiter='\t'))
    assert sum(int(row['bytes']) for row in effects if row['function']=='@seed' and
               row['effect']=='padding_initializer')==4, effects
    assert any(row['function']=='@seed_bits' and row['effect']=='unresolved_scalar_initializer'
               and row['phase_obligation']=='1' and row['read_promotion']=='0'
               for row in effects), effects
    assert unit.read_bytes() == before
    unknown_source, unknown_unit = out/'unknown-role.c', out/'unknown-role.bc'
    unknown_source.write_text(source.read_text().replace('bpf:abi-align:8', 'unknown:record-role'))
    run([*common, '-emit-llvm', '-c', unknown_source, '-o', unknown_unit], out/'unknown-frontend.log',
        record=out/'commands.json', label='unknown-role-source')
    run([tool.resolve(), '--input', unknown_unit, '--btf', image,
         '--table', out/'unknown-writes.tsv', '--report', out/'unknown-report.tsv',
         '--return-layouts', out/'unknown-return-layouts.tsv'],
        out/'unknown-analysis.log', record=out/'commands.json', label='unknown-role-layout')
    unknown = list(csv.DictReader((out/'unknown-report.tsv').open(), delimiter='\t'))
    assert not any(row['origin']=='returned_object_layout' for row in unknown), unknown
    unknown_layouts = list(csv.DictReader((out/'unknown-return-layouts.tsv').open(), delimiter='\t'))
    assert unknown_layouts and all(row['return_storage']=='0' and row['object_layout']=='0'
                                   for row in unknown_layouts), unknown_layouts
    print('CONSTRUCTOR_LAYOUT_CONTROLS 7 errors=0 source_unchanged=1 read_promotions=0')

def alias_controls(tool, out):
    """Shared pointer storage can be observed without resolving its writer."""
    out.mkdir()
    src = out/'slots.c'
    src.write_text("""struct item { int n; };
struct other { int n; };
struct record {
    unsigned long padding;
    union { struct item *left; struct item *right; };
    union { struct item *one; struct other *two; };
    union { struct item *three; unsigned long bits; };
};
struct box { unsigned long prefix; struct record entries[2]; };
struct item *exchange(struct box *p, struct item *v) {
    struct item *old = p->entries[1].left;
    p->entries[1].right = v;
    return old;
}
void clear_slot(struct record *p) { p->left = 0; }
void guarded_slot(struct record *p, struct item *v) {
    if (v) p->right = v;
}
void raw_slot(struct record *p, unsigned long bits) { p->left = (struct item *)bits; }
struct item *mixed(struct record *p, struct item *v) {
    struct item *old = p->one;
    p->one = v;
    return old;
}
struct item *overlay(struct record *p, struct item *v) {
    struct item *old = p->three;
    p->three = v;
    return old;
}
""")
    common = ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', src]
    for name, flags in [('slots.o', []), ('slots.bc', ['-emit-llvm'])]:
        run([*common, *flags, '-o', out/name], out/(name+'.log'),
            record=out/'commands.json', label=name)
    run([tool.resolve(), '--input', out/'slots.bc', '--btf', out/'slots.o',
         '--table', out/'writes', '--report', out/'report', '--load-table', out/'load',
         '--pointer-table', out/'authority', '--nullability', out/'facts',
         '--writer-bounds', out/'bounds'], out/'analysis.log',
        record=out/'commands.json', label='pointer-slots')

    def rows(name):
        with (out/name).open() as stream:
            return list(csv.DictReader(stream, delimiter='\t'))

    read, = rows('bounds.reads.tsv')
    writes = rows('bounds.pointers.tsv')
    assert read['function'] == 'exchange' and read['unresolved_storage'] == '1'
    for row in [read, *writes]:
        assert (row['type'], row['field']) == ('record', '{left,right}'), row
        assert (row['offset'], row['bytes'], row['read_promotion']) == ('8', '8', '0'), row
    assert [(w['function'], w['value_obligation']) for w in writes] == [
        ('exchange', 'unresolved_union_alias/maybe_null'),
        ('clear_slot', 'unresolved_union_alias/null'),
        ('guarded_slot', 'unresolved_union_alias/verify_nonnull_pointee'),
        ('raw_slot', 'unresolved_union_alias/integer_address_not_pointee')]
    assert not rows('authority') and not rows('facts')
    # The representation writes already have load-time ranges, even for
    # the mixed unions whose active member cannot be determined.
    assert [(r['function'], r['offset'], r['size']) for r in rows('load')] == [
        ('exchange', '48', '8'), ('clear_slot', '8', '8'), ('guarded_slot', '8', '8'),
        ('raw_slot', '8', '8'), ('mixed', '16', '8'), ('overlay', '24', '8')]
    assert {r['function'] for r in rows('bounds.unknown.tsv')
            if r['reason'] == 'unresolved_destination_span'} == {
                'exchange', 'clear_slot', 'guarded_slot', 'raw_slot', 'mixed', 'overlay'}


def main():
    global a, args, before, check, expected, f, facts, ir, name, nonnull, old, operation, origin, out, p, pointer, text, w
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    (out/'reference.c').write_text(source)
    run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', out / 'reference.c', '-o', out / 'reference.o'], out / ('btf' + '.log'), record=out / 'commands.json', label='btf')
    for name,operation,check,origin,nonnull in cases:
        text='target datalayout="e-m:e-p:64:64-p1:64:64-i64:64-n8:16:32:64-S128"\n'
        text+='define void @word_store(ptr %n,ptr %v,ptr %w,i32 %c) {\nentry:\n'+check+operation+store+'\n}\n'
        ir=out/(name+'.ll');ir.write_text(text)
        run(['opt-18', '-passes=verify', '-disable-output', ir], out / (name + '-verify' + '.log'), record=out / 'commands.json', label=name + '-verify')
        before=ir.read_bytes()
        args=[a.tool.resolve(),'--input',ir,'--btf',out/'reference.o','--table',out/(name+'.scalar'),
              '--report',out/(name+'.sites'),'--load-table',out/(name+'.load'),
              '--pointer-table',out/(name+'.pointers'),'--nullability',out/(name+'.nulls')]
        run(args, out / (name + '.log'), record=out / 'commands.json', label=name)
        facts=list(csv.DictReader((out/(name+'.nulls')).open(),delimiter='\t'))
        assert len(facts)==1,(name,facts)
        f=facts[0];expected=nonnull
        assert f['nonnull_candidates']==str(int(expected)),(name,f)
        assert f['integer_addresses']==str(int(not origin)),(name,f)
        assert f['writes']=='1' and f['initializers']=='0' and f['nulls']=='0',(name,f)
        # A complete source-value candidate cannot close the phase/L1 proof.
        assert f['effective_nullable']=='1',f
        pointer=list(csv.DictReader((out/(name+'.pointers')).open(),delimiter='\t'))
        assert len(pointer)==1 and pointer[0]['function']=='word_store',pointer
        old=(out/(name+'.nulls')).read_bytes();run(args, out / (name + '-repeat' + '.log'), record=out / 'commands.json', label=name + '-repeat')
        assert (out/(name+'.nulls')).read_bytes()==old
        assert ir.read_bytes()==before
        rows.append(dict(case=name,exact_source_word=int(origin),nonnull_candidates=f['nonnull_candidates'],
            integer_addresses=f['integer_addresses'],obligation=pointer[0]['value_obligation'],
            effective_nullable=f['effective_nullable'],passed=1))
    with(out/'checks.csv').open('w',newline='')as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    alias_controls(a.tool, out/'aliases')
    constructor_controls(a.tool, out/'constructors')
    print(f'SOURCE_POINTER_WORD_CONTROLS {len(rows)} errors=0 source_unchanged=1 read_promotions=0')
