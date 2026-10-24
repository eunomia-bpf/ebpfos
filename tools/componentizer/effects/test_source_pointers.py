#!/usr/bin/env python3
"""Source pointer declarations identify effects, without proving safe accesses."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare
from tools.componentizer.effects.report import without_range_proofs, prior_address_expressions

SOURCE = '''struct leaf {unsigned long value,other;};
struct frame {struct leaf regs[4];};
struct holder {struct frame *frames[2];unsigned select;};
__attribute__((noinline)) static struct frame *current(struct holder *h){return h->frames[h->select];}
int entry(struct holder *h,unsigned long i,unsigned long n){
 struct leaf *reg=&current(h)->regs[i];reg->value=n&7;return 1;
}
'''
OPAQUE = '''struct leaf {unsigned long value,other;};
int entry(void *opaque,unsigned long n){struct leaf *reg=opaque;reg->value=n&7;return 1;}
'''
REFERENCES = '''struct node {unsigned refs;};
struct state {unsigned index;struct node *slots[8];};
__attribute__((noinline)) static void get_ref(struct node *p){__atomic_fetch_add(&p->refs,1,0);}
__attribute__((noinline)) static void put_ref(struct node *p){__atomic_fetch_sub(&p->refs,1,0);}
int entry(struct state *p,unsigned x){p->index=x&7;
 get_ref(p->slots[p->index^(x&7)]);put_ref(p->slots[0]);return 1;}
'''
REFERENCE_LOOP = REFERENCES.replace('unsigned index;', 'unsigned index[8];').replace(
    'int entry(struct state *p,unsigned x){p->index=x&7;\n get_ref(p->slots[p->index^(x&7)]);put_ref(p->slots[0]);return 1;}',
    'int entry(struct state *p,unsigned x,unsigned n){for(unsigned i=0;i<n && i<8;++i){p->index[i]=x&7;'
    'if(i){get_ref(p->slots[p->index[i-1]^(x&7)]);put_ref(p->slots[0]);}}return 1;}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'host', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve();out.mkdir(parents=True, exist_ok=True)
    commands, reports, inputs, rows = [], {}, {}, []

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    cases = [
        ('original', 'original', SOURCE, True, True),
        ('return-only', 'original', SOURCE.replace('return 1;', 'return 7;'), True, True),
        ('source-location', 'original', '\n/* moved */\n'+SOURCE, True, True),
        ('local-name', 'original', SOURCE.replace('reg=', 'selected=').replace('reg->', 'selected->'), True, True),
        ('narrow-value', 'original', SOURCE.replace('n&7', 'n&3'), True, True),
        ('wide-value', 'original', SOURCE.replace('n&7', 'n&15'), False, True),
        ('other-index', 'original', SOURCE.replace('regs[i]', 'regs[i+1]'), False, True),
        ('other-selected-frame', 'original', SOURCE.replace('frames[h->select]', 'frames[h->select+1]'), False, True),
        ('other-field', 'original', SOURCE.replace('reg->value=', 'reg->other='), False, True),
        ('unused-field-layout', 'original', SOURCE.replace('value,other', 'value,renamed'), False, True),
        ('source-dimensions', 'original', SOURCE.replace('regs[4]', 'regs[5]'), False, True),
        ('extra-write', 'original', SOURCE.replace('return 1;', 'reg->other=1;return 1;'), False, True),
        ('integer-address', 'original', SOURCE.replace('&current(h)->regs[i]', '(struct leaf *)i'), False, False),
        ('unknown-callee', 'original', SOURCE.replace('__attribute__((noinline)) static struct frame *current(struct holder *h){return h->frames[h->select];}', 'extern struct frame *current(struct holder *);'), False, False),
        ('outside-pointee', 'original', SOURCE.replace('reg->value=n&7;', '((unsigned long *)reg)[2]=n&7;'), False, False),
        ('source-loop', 'original', SOURCE.replace('reg->value=n&7;', 'for(unsigned long j=0;j<n;++j){reg->value=j&7;reg++;}'), False, True),
        ('nullable-phi', 'original', SOURCE.replace('reg->value=n&7;', 'if(n)reg=0;reg->value=n&7;'), False, True),
        ('opaque', 'opaque', OPAQUE, True, True),
        ('opaque-return', 'opaque', OPAQUE.replace('return 1;', 'return 7;'), True, True),
        ('opaque-narrow', 'opaque', OPAQUE.replace('n&7', 'n&3'), True, True),
        ('opaque-unused-field', 'opaque', OPAQUE.replace('value,other', 'value,renamed'), False, True),
        ('missing-binding', 'opaque', 'missing', False, False),
        ('fragment-binding', 'opaque', 'fragment', False, False),
        ('expression-binding', 'opaque', 'expression', False, False),
        ('ambiguous-binding', 'opaque', OPAQUE.replace('int entry(', 'struct other {unsigned long value,other;};\nint entry(').replace('reg->value=n&7;', 'struct other *alias=opaque;reg->value=n&7;'), False, False),
        ('references', 'references', REFERENCES, True, True),
        ('references-narrow-store', 'references', REFERENCES.replace('p->index=x&7;', 'p->index=x&3;'), False, True),
        ('references-helper', 'references-helper', REFERENCES.replace('int entry(', '__attribute__((noinline)) static void set_index(struct state *p,unsigned x){p->index=x&7;}\nint entry(').replace('int entry(struct state *p,unsigned x){p->index=x&7;', 'int entry(struct state *p,unsigned x){set_index(p,x);'), True, True),
        ('references-helper-narrow', 'references-helper', REFERENCES.replace('int entry(', '__attribute__((noinline)) static void set_index(struct state *p,unsigned x){p->index=x&3;}\nint entry(').replace('int entry(struct state *p,unsigned x){p->index=x&7;', 'int entry(struct state *p,unsigned x){set_index(p,x);'), False, True),
        ('reference-loop', 'reference-loop', REFERENCE_LOOP, True, True),
        ('reference-loop-narrow', 'reference-loop', REFERENCE_LOOP.replace('p->index[i]=x&7;', 'p->index[i]=x&3;'), False, True),
    ]
    for name, family, code, allowed, complete in cases:
        work = out/name;work.mkdir(exist_ok=True);path=work/'source.bc'
        if code.startswith(('struct ', '\n')):
            source=work/'source.c';source.write_text(code)
            run(name+'-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', work/'frontend.bc'])
            run(name+'-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', work/'frontend.bc', '-o', path])
        else:
            text=run(name+'-disassemble', ['llvm-dis-18', inputs[family], '-o', '-'])
            variable=re.search(r'^(!\d+) = !DILocalVariable\(name: "reg",', text, re.MULTILINE).group(1)
            line=next(line for line in text.splitlines(True) if '@llvm.dbg.value(metadata ptr %opaque, metadata '+variable+',' in line)
            if code=='missing':replacement=''
            else:replacement=line.replace('!DIExpression()', '!DIExpression('+('DW_OP_LLVM_fragment, 0, 32' if code=='fragment' else 'DW_OP_deref')+')')
            text=text.replace(line,replacement);path=work/'source.ll';path.write_text(text)
            run(name+'-verify',['opt-18','-passes=verify',path,'-disable-output'])
        inputs[name]=path;pair={}
        for side,reader in [('before',args.before_reader),('after',args.reader)]:
            target=work/(side+'.json')
            run(name+'-'+side,[reader.resolve(),'--input',path,'--function','entry','--shared-state','--output',target,
                *(['--address-diagnostics',work/'addresses.json'] if side=='after' else [])])
            pair[side]=json.loads(target.read_text())
        before,current=pair['before'],pair['after']
        assert not before['complete'],(name,before['unresolved'])
        audited = prior_address_expressions(current['definitions'],json.loads((work/'addresses.json').read_text()))
        assert without_range_proofs(before['definitions'])==without_range_proofs(audited),(name,'source graph changed beyond address conversions')
        assert current['complete']==complete,(name,current['unresolved'])
        reports[name]=current;original=reports[family]
        verdict=compare(original,current)
        host=json.loads(run(name+'-host',[args.host.resolve()],json.dumps(dict(old=original,new=current))))
        own=compare(current,current)
        self_host=json.loads(run(name+'-self-host',[args.host.resolve()],json.dumps(dict(old=current,new=current))))
        assert verdict['allowed']==host['allowed']==allowed,(name,verdict,host)
        assert own['allowed']==self_host['allowed']==complete,(name,own,self_host)
        if complete:assert 'source_pointer_storage' in current,name
        rows.append(dict(case=name,before_complete=0,complete=int(complete),allowed=int(allowed),self_allowed=int(complete),reason=verdict['reason'],kvm_runs=0))
    with (out/'controls.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows),kvm_runs=0)))


if __name__=='__main__':main()
