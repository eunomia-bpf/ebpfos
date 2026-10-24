#!/usr/bin/env python3
"""Exact source address conversions do not establish memory storage or bounds."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE = '''struct state {void *pointer;unsigned long word;};
int entry(struct state *s,unsigned long n,void *p){s->pointer=(void *)(n|1UL);return 1;}
'''
SENTINEL = SOURCE.replace('(void *)(n|1UL)', '(void *)-22L')
ADDRESS = SOURCE.replace('s->pointer=(void *)(n|1UL)', 's->word=(unsigned long)p')
MEMORY = '''struct item {unsigned long value,other;};
int entry(unsigned long n){struct item *p=(struct item *)n;p->value=1;return 1;}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'host', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve();out.mkdir(parents=True, exist_ok=True)
    commands, rows, reports, old_reports = [], [], {}, {}

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        p = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=p.returncode, stdout=p.stdout, stderr=p.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        p.check_returncode();return p.stdout

    cases = [
        ('original', 'original', SOURCE, True, True),
        ('return-only', 'original', SOURCE.replace('return 1;', 'return 7;'), True, True),
        ('source-location', 'original', '\n/* moved */\n'+SOURCE, True, True),
        ('other-address', 'original', SOURCE.replace('n|1UL', 'n|3UL'), False, True),
        ('other-input', 'original', SOURCE.replace('n|1UL', '(unsigned long)p|1UL'), False, True),
        ('narrow-address', 'original', SOURCE.replace('n|1UL', '(unsigned int)n|1U'), False, True),
        ('negative-address', 'original', SOURCE.replace('n|1UL', '-(long)n'), False, True),
        ('extra-store', 'original', SOURCE.replace('return 1;', 's->word=n;return 1;'), False, True),
        ('sentinel', 'sentinel', SENTINEL, True, True),
        ('sentinel-return', 'sentinel', SENTINEL.replace('return 1;', 'return 7;'), True, True),
        ('other-sentinel', 'sentinel', SENTINEL.replace('-22L', '-12L'), False, True),
        ('positive-sentinel', 'sentinel', SENTINEL.replace('-22L', '22L'), False, True),
        ('null-sentinel', 'sentinel', SENTINEL.replace('-22L', '0L'), False, True),
        ('pointer-to-integer', 'pointer-to-integer', ADDRESS, True, True),
        ('pointer-to-integer-offset', 'pointer-to-integer', ADDRESS.replace('(unsigned long)p;', '(unsigned long)p+1;'), False, True),
        ('pointer-to-integer-narrow', 'pointer-to-integer', ADDRESS.replace('(unsigned long)p;', '(unsigned int)(unsigned long)p;'), False, True),
        ('pointer-to-integer-control', 'pointer-to-integer-control', ADDRESS.replace('s->word=', 'if((unsigned long)p>=-4095UL)s->word='), True, True),
        ('other-error-test', 'pointer-to-integer-control', ADDRESS.replace('s->word=', 'if((unsigned long)p>=-4094UL)s->word='), False, True),
        ('round-trip-value', 'round-trip-value', SOURCE.replace('(n|1UL)', '((unsigned long)p)'), True, True),
        ('round-trip-offset', 'round-trip-value', SOURCE.replace('(n|1UL)', '((unsigned long)p+8)'), False, True),
        ('constant-global-address', 'constant-global-address', ADDRESS.replace('int entry(', 'unsigned long counter;\nint entry(').replace('(unsigned long)p;', '(unsigned long)&counter;'), True, True),
        ('constant-global-offset', 'constant-global-address', ADDRESS.replace('int entry(', 'unsigned long counter;\nint entry(').replace('(unsigned long)p;', '(unsigned long)(&counter+1);'), False, True),
        ('integer-memory-write', 'integer-memory-write', MEMORY, False, False),
        ('integer-memory-read', 'integer-memory-read', MEMORY.replace('p->value=1;', 'return p->value;'), False, False),
        ('integer-memory-round-trip', 'integer-memory-round-trip', MEMORY.replace('unsigned long n)', 'struct item *original)').replace('(struct item *)n', '(struct item *)((unsigned long)original|1UL)'), False, False),
        ('integer-memory-select', 'integer-memory-select', MEMORY.replace('unsigned long n)', 'struct item *good,unsigned long n)').replace('struct item *p=(struct item *)n;', 'struct item *p=n&1?good:(struct item *)n;'), False, False),
        ('integer-memory-phi', 'integer-memory-phi', MEMORY.replace('unsigned long n)', 'struct item *good,unsigned long n)').replace('struct item *p=(struct item *)n;', 'struct item *p;if(n&1)p=good;else p=(struct item *)n;'), False, False),
        ('integer-memory-indexed', 'integer-memory-indexed', MEMORY.replace('p->value=1;', 'p[n&3].value=1;'), False, False),
        ('integer-memory-helper', 'integer-memory-helper', MEMORY.replace('int entry(', '__attribute__((noinline)) static struct item *address(unsigned long n){return (struct item *)n;}\nint entry(').replace('p=(struct item *)n', 'p=address(n)'), False, False),
        ('integer-memory-forwarded', 'integer-memory-forwarded', MEMORY.replace('int entry(', '__attribute__((noinline)) static struct item *forward(struct item *p){return p;}\nint entry(').replace('p=(struct item *)n', 'p=forward((struct item *)n)'), False, False),
        ('function-address', 'function-address', ADDRESS.replace('int entry(', 'void callee(void){}\nint entry(').replace('(unsigned long)p;', '(unsigned long)&callee;'), False, False),
        ('other-address-space', 'other-address-space', SOURCE.replace('(void *)(n|1UL)', '(void *)((__attribute__((address_space(1))) void *)n)'), False, False),
        ('undefined-address', 'undefined-address', SOURCE.replace('s->pointer=(void *)(n|1UL)', 'void *uninitialized;s->pointer=uninitialized'), False, False),
    ]
    for name, family, code, allowed, complete in cases:
        work=out/name;work.mkdir(exist_ok=True);source=work/'source.c';source.write_text(code)
        run(name+'-compile', ['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',source,'-o',work/'frontend.bc'])
        run(name+'-promote', ['opt-18','-passes=sroa,mem2reg'+('' if name=='integer-memory-phi' else ',simplifycfg'),work/'frontend.bc','-o',work/'source.bc'])
        for side, reader in [('before', args.before_reader), ('after', args.reader)]:
            run(name+'-'+side, [reader.resolve(),'--input',work/'source.bc','--function','entry','--shared-state','--output',work/(side+'.json'),
                               *(['--address-diagnostics',work/'addresses.json'] if side=='after' else [])])
        old=json.loads((work/'before.json').read_text());effect=json.loads((work/'after.json').read_text())
        reports.setdefault(family,effect);old_reports.setdefault(family,old)
        result=compare(reports[family],effect);prior=compare(old_reports[family],old)
        host=json.loads(run(name+'-host',[args.host.resolve()],json.dumps(dict(old=reports[family],new=effect))))
        own=compare(effect,effect)
        self_host=json.loads(run(name+'-self-host',[args.host.resolve()],json.dumps(dict(old=effect,new=effect))))
        assert effect['complete']==own['allowed']==self_host['allowed']==complete,(name,effect['unresolved'])
        assert result['allowed']==host['allowed']==allowed,(name,result,host)
        if name.startswith('integer-memory-'):
            assert 'unresolved_shared_memory_base' in effect['unresolved'],(name,effect['unresolved'])
        rows.append(dict(case=name,before_complete=int(old['complete']),complete=int(complete),allowed=int(allowed),self_allowed=int(complete),
                         before_allowed=int(prior['allowed']),reason=result['reason'],kvm_runs=0))
    with (out/'controls.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows),kvm_runs=0)))


if __name__ == '__main__':main()
