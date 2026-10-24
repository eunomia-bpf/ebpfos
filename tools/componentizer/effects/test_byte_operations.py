#!/usr/bin/env python3
"""Exercise source byte effects through the shared checker and RT host preflight.

The optional original-image cohort is selected from the shared effects CSV.
These are source comparisons, with no verifier or execution credit.
"""
import argparse
import csv
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE = '''
struct state { unsigned char bytes[128]; union { unsigned long x, y; } u; unsigned char *next; };
int entry(struct state *s, struct state *t, unsigned long n) {
 __builtin_memcpy(s->bytes+8,t->bytes+16,32); return 1;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader', type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--image', type=Path)
    parser.add_argument('--inventory', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert bool(args.image) == bool(args.inventory)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows, reports = [], [], {}

    def run(label, argv, data=None, expected=0):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, text=True, capture_output=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert result.returncode == expected, (label, result.returncode, result.stderr)
        return result.stdout

    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'support'], text=True))
    host = out / 'host-check'
    run('host-build', ['clang++-18', '-O2', ROOT / 'tools/componentizer/effects/test_contract_host.cpp',
                       *flags, '-std=c++17', '-fexceptions', '-o', host])

    def read(name, bitcode, function='entry', reader=None):
        path = out / (name + '.json')
        run(name + '-read', [(reader or args.reader).resolve(), '--input', bitcode,
                            '--function', function, '--shared-state', '--output', path])
        return json.loads(path.read_text())

    def source(name, code):
        path = out / (name + '.c')
        path.write_text(code)
        raw, bitcode = out / (name + '-raw.bc'), out / (name + '.bc')
        run(name + '-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names',
                                '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', path, '-o', raw])
        run(name + '-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', raw, '-o', bitcode])
        reports[name] = read(name, bitcode)
        return reports[name]

    def check(name, old, candidate, allowed, complete, extensions=None):
        assert candidate['complete'] == complete, (name, candidate)
        verdict = compare(old, candidate, extensions)
        actual = json.loads(run(name + '-host', [host], json.dumps(
            dict(old=old, new=candidate, extensions=extensions))))
        assert verdict['allowed'] == actual['allowed'] == allowed, (name, verdict, actual)
        own = compare(candidate, candidate)
        self_host = json.loads(run(name + '-self-host', [host], json.dumps(dict(old=candidate, new=candidate))))
        assert own['allowed'] == self_host['allowed'] == complete
        (out / (name + '-comparison.json')).write_text(json.dumps(
            dict(tool=verdict, host=actual, self_tool=own, self_host=self_host), indent=2))
        rows.append(dict(case=name, passed=1, allowed=int(allowed), complete=int(complete),
                         self_allowed=int(own['allowed']), reason=verdict['reason'], kvm_runs=0))

    old = source('copy', SOURCE)
    assert old['complete'], old
    assert old['definitions']['$entry']['blocks'][0]['events'][0]['kind'] == 'byte_operation'
    check('equal-copy', old, old, True, True)
    variants = {
        'return-only': (SOURCE.replace('return 1;', 'return 9;'), True, True),
        'source-location': ('\n/* relocation */\n' + SOURCE, True, True),
        'copy-shorter': (SOURCE.replace(',32)', ',16)'), False, True),
        'copy-longer': (SOURCE.replace(',32)', ',64)'), False, True),
        'different-destination': (SOURCE.replace('s->bytes+8', 's->bytes+9'), False, True),
        'different-source': (SOURCE.replace('t->bytes+16', 't->bytes+17'), False, True),
        'different-object': (SOURCE.replace('t->bytes+16', 's->bytes+16'), False, True),
        'memmove': (SOURCE.replace('__builtin_memcpy', '__builtin_memmove'), False, True),
        'inline-copy': (SOURCE.replace('__builtin_memcpy', '__builtin_memcpy_inline'), False, True),
        'variable-size': (SOURCE.replace(',32)', ',n)'), False, False),
        'union-destination': (SOURCE.replace('s->bytes+8,t->bytes+16,32', '&s->u,t->bytes+16,8'), False, False),
        'union-source': (SOURCE.replace('t->bytes+16,32', '&t->u,8'), False, False),
        'cross-union': (SOURCE.replace('s->bytes+8,t->bytes+16,32', 's->bytes+120,t->bytes+16,16'), False, False),
        'loaded-destination': (SOURCE.replace('s->bytes+8', 's->next'), False, False),
        'loaded-source': (SOURCE.replace('t->bytes+16', 't->next'), False, False),
        'negative-offset': (SOURCE.replace('s->bytes+8', 's->bytes-1'), False, False),
        'outside-object': (SOURCE.replace('s->bytes+8', 's->bytes+144'), False, False),
        'dynamic-offset': (SOURCE.replace('s->bytes+8', 's->bytes+n'), False, False),
        'conditional-copy': (SOURCE.replace(' __builtin_memcpy', ' if(n) __builtin_memcpy'), True, True),
        'conditional-copy-changed-size': (SOURCE.replace(' __builtin_memcpy', ' if(n) __builtin_memcpy').replace(',32)', ',16)'), False, True),
        'additional-fill': (SOURCE.replace('return 1;', '__builtin_memset(s->bytes+64,0,8); return 1;'), False, True),
        'erased-storage-extent': (SOURCE.replace('struct state *s, struct state *t', 'unsigned char *s, unsigned char *t')
                                 .replace('s->bytes+8', 's+8').replace('t->bytes+16', 't+16'), False, False),
        'opaque-call': (SOURCE.replace('return 1;', 'extern void opaque(void); opaque(); return 1;'), False, False),
    }
    for name, (code, allowed, complete) in variants.items():
        check(name, old, source(name, code), allowed, complete)
    fill = source('fill', SOURCE.replace('__builtin_memcpy(s->bytes+8,t->bytes+16,32)',
                                        '__builtin_memset(s->bytes+8,0,32)'))
    check('equal-fill', fill, fill, True, True)
    fill_changed = source('fill-changed', (out / 'fill.c').read_text().replace(',0,32)', ',1,32)'))
    check('fill-value', fill, fill_changed, False, True)
    fill_variable = source('fill-variable', (out / 'fill.c').read_text().replace(',0,32)', ',n,32)'))
    check('fill-expression', fill, fill_variable, False, True)
    move = reports['memmove']
    check('equal-move', move, move, True, True)
    inline = reports['inline-copy']
    check('equal-inline-copy', inline, inline, True, True)
    extension = dict(format=1, write_ranges=[dict(path='/definitions/$entry/blocks/0/events/0',
                                                 bits=64, minimum='0', maximum='255')])
    check('extension-never-waives-copy-size', old, reports['copy-longer'], False, True, extension)
    check('extension-never-waives-copy-source', old, reports['different-source'], False, True, extension)
    # Change actual intrinsic properties, without changing the byte operands.
    assembly = run('copy-disassemble', ['llvm-dis-18', out / 'copy.bc', '-o', '-'])
    for name, before, after in [('volatile', 'i1 false)', 'i1 true)'),
                                ('destination-alignment', 'ptr align 1', 'ptr align 2')]:
        assert before in assembly
        mutated = assembly.replace(before, after, 1)
        path = out / (name + '.ll')
        path.write_text(mutated)
        bitcode = out / (name + '.bc')
        run(name + '-assemble', ['llvm-as-18', path, '-o', bitcode])
        check(name, old, read(name, bitcode), False, True)
    name = 'atomic-copy'
    path, bitcode = out / (name + '.ll'), out / (name + '.bc')
    atomic = assembly.replace('llvm.memcpy.p0.p0.i64', 'llvm.memcpy.element.unordered.atomic.p0.p0.i64')
    atomic = atomic.replace('i1 false)', 'i32 1)').replace('i1 immarg)', 'i32 immarg)')
    assert atomic != assembly and 'i32 immarg)' in atomic
    path.write_text(atomic)
    run(name + '-assemble', ['llvm-as-18', path, '-o', bitcode])
    check(name, old, read(name, bitcode), False, False)
    # Source aliases and qualifiers retain their identity in the contract;
    # only the byte-extent lookup follows them to the represented object.
    wrapped = {
        'typedef-storage': ('typedef struct state state_t;', 'state_t *s, state_t *t'),
        'nested-typedef-storage': ('typedef struct state first_t; typedef first_t state_t;',
                                    'state_t *s, state_t *t'),
        'const-source-storage': ('', 'struct state *s, const struct state *t'),
        'qualified-typedef-storage': ('typedef const struct state source_t;',
                                      'struct state *s, source_t *t'),
        'typedef-pointer-storage': ('typedef struct state *state_ptr;', 'state_ptr s, state_ptr t'),
    }
    for name, (declaration, parameters) in wrapped.items():
        code = SOURCE.replace('int entry(', declaration + '\nint entry(')
        code = code.replace('struct state *s, struct state *t', parameters)
        effect = source(name, code)
        check(name + '-same', effect, effect, True, True)
        check(name + '-return', effect, source(name + '-return', code.replace('return 1;', 'return 9;')), True, True)
        check(name + '-layout-retained', old, effect, False, True)
    alias_code = (out / 'typedef-storage.c').read_text()
    outside = source('typedef-outside-object', alias_code.replace('s->bytes+8', 's->bytes+144'))
    check('typedef-outside-object', reports['typedef-storage'], outside, False, False)
    union_code = '''union cell { unsigned char bytes[128]; unsigned long word; };
typedef union cell cell_t;
int entry(cell_t *s, cell_t *t) { __builtin_memcpy(s->bytes+8,t->bytes+16,32); return 1; }
'''
    union = source('typedef-union', union_code)
    check('typedef-union', union, union, False, False)
    incomplete = source('typedef-incomplete', '''struct cell; typedef struct cell cell_t;
int entry(cell_t *s, cell_t *t) { __builtin_memcpy((char *)s+8,(char *)t+16,32); return 1; }
''')
    check('typedef-incomplete', incomplete, incomplete, False, False)
    global_code = '''typedef unsigned char buffer_t[128]; static buffer_t target, origin;
int entry(void) { __builtin_memcpy(target+8,origin+16,32); return 1; }
'''
    global_effect = source('typedef-global', global_code)
    check('typedef-global', global_effect, global_effect, True, True)
    check('typedef-global-source-change', global_effect,
          source('typedef-global-source-change', global_code.replace('origin+16', 'target+16')), False, True)
    check('typedef-global-layout-retained', global_effect,
          source('typedef-global-layout-change', global_code.replace('buffer_t', 'renamed_t')), False, True)
    # RT's public batch path must consume the same source contracts.
    for name, allowed in [('return-only', True), ('copy-longer', False), ('variable-size', False)]:
        destination = out / ('runtime-' + name)
        run('runtime-' + name, [sys.executable, ROOT / 'tools/rt.py', 'compatibility',
            '--old', out / 'copy.bc', '--new', out / (name + '.bc'), '--reader', args.reader.resolve(),
            '--shared-state', '--function', 'entry', '--out', destination], expected=0 if allowed else 1)
        verdict = json.loads((destination / 'comparison.json').read_text())
        assert verdict['allowed'] == allowed
        rows.append(dict(case='runtime-' + name, passed=1, allowed=int(allowed), complete='',
                         self_allowed='', reason=verdict['reason'], kvm_runs=0))

    if args.image:
        bulk, calls = set(), set()
        with args.inventory.open() as stream:
            for row in csv.DictReader(stream):
                if row['kind'] == 'memory_effect' and row['operation'] in ('bulk_copy', 'bulk_fill'):
                    bulk.add(row['function'])
                if row['kind'] in ('call', 'assembly'):
                    calls.add(row['function'])
        selected = sorted(bulk - calls)
        assert selected, 'no original bulk-operation leaf functions'
        (out / 'selected-functions.json').write_text(json.dumps(selected, indent=2))
        extracted = out / 'original-leaves.bc'
        run('extract-original-leaves', ['llvm-extract-18', *['--func=' + name for name in selected],
                                        args.image.resolve(), '-o', extracted])
        for index, function in enumerate(selected):
            name = 'original-' + str(index)
            effect = read(name, extracted, function)
            check(name, effect, effect, effect['complete'], effect['complete'])
            rows[-1]['function'] = function
            if args.baseline:
                baseline = read(name + '-baseline', extracted, function, args.baseline)
                rows[-1]['baseline_complete'] = int(baseline['complete'])
                assert not baseline['complete'] or effect['complete'], (function, baseline, effect)

    with (out / 'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=['case', 'passed', 'allowed', 'complete', 'self_allowed',
            'reason', 'function', 'baseline_complete', 'kvm_runs'], lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    print(json.dumps(dict(controls=len(rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
