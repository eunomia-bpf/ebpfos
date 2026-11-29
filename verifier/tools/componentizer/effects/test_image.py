#!/usr/bin/env python3
"""Exercise field writes, source protocol uses, direct inventory output."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from verifier.tools.componentizer.effects.image import summarize

SOURCE = r'''
struct cell { unsigned long n; struct cell *next; } object;
extern void spin_lock(struct cell *);
extern void spin_unlock(struct cell *);
extern void rcu_read_lock(void);
extern void rcu_read_unlock(void);
extern void refcount_inc(unsigned long *);
void update(struct cell *p,unsigned long x) {
 spin_lock(p); rcu_read_lock(); refcount_inc(&p->n);
 p->n=x&7; p->next=0; asm volatile("":::"memory"); p->next=&object;
 rcu_read_unlock(); spin_unlock(p);
}
void indirect(struct cell *p,void (*callback)(struct cell *)) { callback(p); }
void constant(struct cell *p) { p->n=5; }
void copy(struct cell *p) { __builtin_memset(p,0,sizeof(*p)); }
struct cell *exchange(struct cell *p) { return __atomic_exchange_n(&p->next,&object,0); }
int replace(struct cell *p,struct cell **old) { return __atomic_compare_exchange_n(&p->next,old,&object,0,0,0); }
'''


def refusal_location_cases():
    from verifier.tools.componentizer.effects.sites import refusal_scope
    assert refusal_scope('recursive call from %s() to %s()\n', None) == "PROGRAM"
    assert refusal_scope('recursive call from %s() to %s()\n', 7) == "INSTRUCTION"
    assert refusal_scope("instruction refusal", None) == "UNAVAILABLE"
    from verifier.tools.componentizer.effects.sites import native_provider_gap
    assert native_provider_gap('cannot find address for kernel function missing_provider\n') == "missing_provider"
    assert native_provider_gap("instruction refusal") == ""
    from verifier.tools.componentizer.effects.sites import refusal_location
    exit_instruction = bytes.fromhex("9500000000000000")
    functions = [
        dict(function="entry", program_start=0, code=exit_instruction * 2,
             lines=[dict(instruction=0, file="kernel/sample.c", line=10)]),
        dict(function="helper", program_start=2, code=exit_instruction * 3,
             lines=[dict(instruction=0, file="kernel/sample.c", line=0),
                    dict(instruction=1, file="kernel/sample.c", line=25)]),
    ]
    assert refusal_location(functions, 1)["function"] == "entry"
    assert refusal_location(functions, 2)["source"]["line"] == 0
    refusal = refusal_location(functions, 3)
    assert refusal["function"] == "helper"
    assert refusal["instruction"] == 3
    assert refusal["source"]["line"] == 25
    assert refusal_location(functions, 5) is None
    assert refusal_location(functions, None) is None


def main():
    refusal_location_cases()
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('field-reader', 'protocol-reader', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    r = a.out.resolve()
    r.mkdir(parents=True, exist_ok=True)
    commands, results = [], []
    def run(label, argv, expected=0, env=None):
        argv = list(map(str, argv))
        q = subprocess.run(argv, capture_output=True, text=True, env=env)
        commands.append(dict(label=label, argv=argv, rc=q.returncode, stdout=q.stdout, stderr=q.stderr))
        (r / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert q.returncode == expected, (label, q.returncode, q.stderr)
        return q.stdout
    def check(name, passed):
        assert passed, name
        results.append(dict(check=name, passed=1, kvm_runs=0))
    source = r / 'source.c'
    source.write_text(SOURCE)
    run('btf', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', source, '-o', r / 'source.o'])
    def compile_ir():
        run('ir', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', r / 'source.bc'])
    compile_ir()
    argv = [sys.executable, '-c', 'from verifier.tools.componentizer.effects.image import main; main()', '--input', r / 'source.bc', '--btf', r / 'source.o',
            '--field-reader', a.field_reader.resolve(), '--protocol-reader', a.protocol_reader.resolve(),
            '--output', r / 'effects.csv', '--summary', r / 'summary.csv']
    first = json.loads(run('first', argv).splitlines()[-1])
    with (r / 'effects.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    check('every_definition', {x['function'] for x in rows if x['kind'] == 'function'} ==
          {'update', 'indirect', 'constant', 'copy', 'exchange', 'replace'})
    check('source_protocol_families', {x['kind'] for x in rows if x['function'] == 'update'} >=
          {'lock', 'rcu', 'refcount', 'call'})
    check('indirect_callee_remains_unknown', any(x['kind'] == 'call' and x['operation'] == 'indirect' for x in rows))
    check('masked_write_range', any(x['function'] == 'update' and x['field'] == 'n' and x['maximum'] == '7' for x in rows))
    check('exact_write_range', any(x['function'] == 'constant' and x['minimum'] == x['maximum'] == '5' for x in rows))
    scalar_writes = [x for x in rows if x['source'] == 'source_scalar_writer']
    check('every_scalar_write_has_width', scalar_writes and all(x['bytes'] in ('1', '2', '4', '8') for x in scalar_writes))
    check('scalar_write_width_matches_source', any(x['function'] == 'constant' and x['bytes'] == '8' for x in scalar_writes))
    writes = [x for x in rows if x['kind'] == 'field_write' and x['function'] == 'update' and x['field'] == 'next']
    check('individual_pointer_writes', len(writes) == 2 and len({x['instruction'] for x in writes}) == 2)
    check('null_write_retained', any(x['value_kind'] == 'null' for x in writes))
    check('exchange_is_new_word', any(x['function'] == 'exchange' and x['source'] == 'source_pointer_writer' for x in rows))
    check('conditional_compare_exchange', any(x['function'] == 'replace' and x['source'] == 'source_pointer_writer'
          and 'conditional=1' in x['detail'] for x in rows))
    check('bulk_effects_retained', any(x['kind'] == 'memory_effect' and x['operation'] == 'bulk_fill' for x in rows))
    check('no_read_promotions', all(x['read_promotion'] == '0' for x in rows))
    source.write_text(SOURCE.replace('p->n=5', 'p->n=1024'))
    compile_ir()
    changed = json.loads(run('changed', argv).splitlines()[-1])
    with (r / 'effects.csv').open() as stream:
        check('changed_range_visible', any(x['function'] == 'constant' and x['minimum'] == x['maximum'] == '1024'
                                          for x in csv.DictReader(stream)))
    with (r / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['check', 'passed', 'kvm_runs'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
    print('shared image controls', len(results))
