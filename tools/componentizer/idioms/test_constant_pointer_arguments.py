#!/usr/bin/env python3
"""Constant address binding preserves real bodies, source types and other call sites."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('units', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, capture_output=True, text=True)
        (args.out / (label + '.log')).write_text(p.stdout + p.stderr)
        commands.append(dict(label=label, argv=argv, rc=p.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        p.check_returncode()
        assert 'ignoring invalid debug info' not in p.stderr, label
        return p.stdout

    fixture = Path(__file__).parent / 'fixtures/scalar_arg_pointer_tail.c'
    original = fixture.read_text()
    clone = '__ebpfos_null_args_eight_optional_outputs_4'
    summaries = {}
    for variant in ('null', 'dynamic', 'missing-debug'):
        source = args.out / (variant + '.c')
        source.write_text(original.replace('(volatile word *)0, seed,', 'last, seed,')
                          if variant == 'dynamic' else original)
        native = args.out / (variant + '.bc')
        run(variant + '-source', ['clang-18', '-O2', '-g' if variant != 'missing-debug' else '-g0',
                                 '-DNULL_ARGUMENT_CONTROL', '-emit-llvm', '-c', source, '-o', native])
        prepared = args.out / (variant + '-prepared')
        run(variant + '-prepare', [args.units.resolve(), '--prepare', '--input', native, '--out', prepared])
        run(variant + '-verify', ['opt-18', '-passes=verify', prepared / 'linked.bc', '-disable-output'])
        text = run(variant + '-ir', ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
        assert ('define internal i64 @' + clone in text) == (variant == 'null')
        summaries[variant] = dict(specialized=variant == 'null')
        if variant != 'null':
            continue
        prototype = next(line for line in text.splitlines() if line.startswith('define') and '@' + clone + '(' in line)
        assert prototype.count('ptr ') == 4 and 'i1 noundef zeroext' in prototype and 'i16 noundef zeroext' in prototype
        full = next(line for line in text.splitlines() if line.startswith('define') and '@eight_optional_outputs(' in line)
        assert full.count('ptr ') == 5
        call = next(line for line in text.splitlines() if 'call i64 @' + clone + '(' in line)
        assert call.count('ptr ') == 4 and 'ptr null' not in call
        nodes = dict(re.findall(r'^!(\d+) = (.*)$', text, re.MULTILINE))
        scope = re.search(r'!dbg !(\d+)', prototype)[1]
        assert 'name: "' + clone + '"' in nodes[scope]
        variables = [value for value in nodes.values() if 'DILocalVariable(' in value and 'scope: !' + scope + ',' in value]
        optional = next(value for value in variables if 'name: "optional"' in value)
        assert 'arg:' not in optional
        for name, index in [('a', 1), ('b', 2), ('c', 3), ('d', 4), ('seed', 5), ('active', 6), ('amount', 7)]:
            assert any('name: "' + name + '"' in value and 'arg: ' + str(index) + ',' in value for value in variables)
        again = args.out / 'repeat-prepared'
        run('repeat-prepare', [args.units.resolve(), '--prepare', '--input', prepared / 'linked.bc', '--out', again])
        repeated = run('repeat-ir', ['llvm-dis-18', again / 'linked.bc', '-o', '-'])
        assert text.splitlines()[1:] == repeated.splitlines()[1:]
        extracted = args.out / 'extracted'
        run('extract', [args.units.resolve(), '--input', prepared / 'linked.bc', '--out', extracted])
        rows = list(csv.DictReader((extracted / 'functions-0.tsv').open(), delimiter='\t'))
        driver = next(row for row in rows if row['function'] == '__v_scalar_driver')
        imported = run('imported-ir', ['llvm-dis-18', extracted / (driver['id'] + '.bc'), '-o', '-'])
        assert 'declare' in imported and '@' + clone + '(' in imported
        assert '!ebpfos.source.value-abi' in imported
        # The partially bound export must retain the remaining source types
        # when the caller and body are compiled in different units.
        body = next(row for row in rows if row['function'] == clone)
        body_unit = extracted / (body['id'] + '.bc')
        driver_unit = extracted / (driver['id'] + '.bc')
        definition = run('definition-ir', ['llvm-dis-18', body_unit, '-o', '-'])
        attachment = re.search(r'!ebpfos.source.value-abi !(\d+)', definition)[1]
        md = dict(re.findall(r'^!(\d+) = (.*)$', definition, re.MULTILINE))
        logical = re.search(r'!\{!(\d+)\}', md[attachment])[1]
        types = re.search(r'types: !(\d+)', md[logical])[1]
        entries = re.findall(r'!(\d+)', md[types])
        entries[1] = '1000003'
        wrong = args.out / 'wrong-source.ll'
        wrong.write_text(definition.replace('!ebpfos.source.value-abi !' + attachment,
                         '!ebpfos.source.value-abi !1000000') + '\n!1000000 = !{!1000001}\n' +
                         '!1000001 = !DISubroutineType(types: !1000002)\n' +
                         '!1000002 = !{' + ', '.join('!' + x for x in entries) + '}\n' +
                         '!1000003 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !1000004, size: 64)\n' +
                         '!1000004 = !DIBasicType(name: "wrong_storage32", size: 32, encoding: DW_ATE_unsigned)\n')
        wrong_unit = args.out / 'wrong-source.bc'
        run('wrong-source-verify', ['opt-18', '-passes=verify', wrong, '-o', wrong_unit])
        members = args.out / 'members'
        members.write_text('__v_scalar_driver\n' + clone + '\n')
        for label, target in [('matching', body_unit), ('wrong', wrong_unit)]:
            table = args.out / (label + '-units.tsv')
            table.write_text('function\tunit\n__v_scalar_driver\t' + str(driver_unit.resolve()) +
                             '\n' + clone + '\t' + str(target.resolve()) + '\n')
            argv = [str(args.linker.resolve()), '--units', str(table.resolve()),
                    '--members', str(members.resolve()), '--out', str((args.out / (label + '-linked.bc')).resolve()),
                    '--graph', str((args.out / (label + '-graph.tsv')).resolve())]
            result = subprocess.run(argv, capture_output=True, text=True)
            (args.out / (label + '-link.log')).write_text(result.stdout + result.stderr)
            commands.append(dict(label=label + '-link', argv=argv, rc=result.returncode))
            (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
            if label == 'wrong':
                assert result.returncode and 'component unit source type mismatch' in result.stderr
            else:
                result.check_returncode()
        # Keep updateable bindings and musttail interfaces at the full type.
        base = run('unprepared-ir', ['llvm-dis-18', native, '-o', '-'])
        base = re.sub(r'^; ModuleID =.*\n', '', base)
        line = next(x for x in base.splitlines() if 'call i64 @eight_optional_outputs(' in x)
        bound = args.out / 'binding.ll'
        bound.write_text(base.replace(line, line + ', !ebpfos.binding !1000000') + '\n!1000000 = !{}\n')
        tail = args.out / 'musttail.ll'
        tail.write_text(base + '''
define i64 @tail_caller(ptr %a, ptr %b, ptr %c, ptr %d, ptr %e, i64 %seed, i1 %active, i16 %amount) {
 %result = musttail call i64 @eight_optional_outputs(ptr %a, ptr %b, ptr %c, ptr %d, ptr null, i64 %seed, i1 %active, i16 %amount)
 ret i64 %result
}
''')
        for label, path in [('binding', bound), ('musttail', tail)]:
            run(label + '-source-verify', ['opt-18', '-passes=verify', path, '-disable-output'])
            out = args.out / (label + '-prepared')
            run(label + '-prepare', [args.units.resolve(), '--prepare', '--input', path, '--out', out])
            run(label + '-verify', ['opt-18', '-passes=verify', out / 'linked.bc', '-disable-output'])
            result = run(label + '-ir', ['llvm-dis-18', out / 'linked.bc', '-o', '-'])
            if label == 'binding':
                assert 'define internal i64 @' + clone not in result
            else:
                assert 'musttail call i64 @eight_optional_outputs(' in result
        # A newly cloned recursive call with the same bound value reuses the
        # same body. The changed signature must never reach a full-arity call.
        recursive = args.out / 'recursive.ll'
        index = base.index('define dso_local i64 @eight_optional_outputs(')
        insertion = base.index('\n', base.index('{', index)) + 1
        location = re.search(r'!dbg !(\d+)', base[insertion:])[1]
        recursive.write_text(base[:insertion] + '  %recursive = call i64 @eight_optional_outputs(ptr %0, ptr %1, ptr %2, ptr %3, ptr null, i64 %5, i1 %6, i16 %7), !dbg !' + location + '\n' + base[insertion:])
        run('recursive-source-verify', ['opt-18', '-passes=verify', recursive, '-disable-output'])
        out = args.out / 'recursive-prepared'
        run('recursive-prepare', [args.units.resolve(), '--prepare', '--input', recursive, '--out', out])
        run('recursive-verify', ['opt-18', '-passes=verify', out / 'linked.bc', '-disable-output'])
        result = run('recursive-ir', ['llvm-dis-18', out / 'linked.bc', '-o', '-'])
        assert result.count('define internal i64 @' + clone + '(') == 1
        assert 'call i64 @' + clone + '(' in result
    # Different globals and different offsets at the same bound positions
    # must not reuse one specialized body. Exercise the production preparation
    # order, rather than binding before its existing address-argument rules.
    constant_fixture = fixture.with_name('constant_pointer_inputs.c')
    constant_source = constant_fixture.read_text()
    constant_cases = {}
    for variant in ('immutable', 'mutable', 'external'):
        source = args.out / ('constant-' + variant + '.c')
        text = constant_source
        if variant == 'mutable':
            text = text.replace('static const word first', 'static word first').replace(
                'static const word second', 'static word second')
        elif variant == 'external':
            text = re.sub(r'static const word (first|second)\[8\] = .*?;',
                          r'extern const word \1[8];', text)
        source.write_text(text)
        bitcode = source.with_suffix('.bc')
        run('constant-' + variant + '-source', ['clang-18', '-O2', '-g', '-emit-llvm',
                                               '-c', source, '-o', bitcode])
        prepared = args.out / ('constant-' + variant + '-prepared')
        run('constant-' + variant + '-prepare', [args.units.resolve(), '--prepare',
                                                '--input', bitcode, '--out', prepared])
        run('constant-' + variant + '-verify', ['opt-18', '-passes=verify',
                                               prepared / 'linked.bc', '-disable-output'])
        text = run('constant-' + variant + '-ir', ['llvm-dis-18',
                                                  prepared / 'linked.bc', '-o', '-'])
        bodies = re.findall(r'(?ms)^define[^\n]*@(__ebpfos_constant_args_constant_step[^ (]*)[^\n]*\n(.*?)^}', text)
        assert len(bodies) == (4 if variant == 'immutable' else 0), (variant, bodies)
        constant_cases[variant] = dict(bound_bodies=len(bodies))
        if variant != 'immutable':
            continue
        addresses = set()
        for name, body in bodies:
            prototype = next(line for line in text.splitlines()
                             if line.startswith('define') and '@' + name + '(' in line)
            assert prototype.count('ptr ') == 4 and 'i64 noundef' in prototype
            table = 'first' if '@first' in body else 'second'
            assert '@' + table in body
            offset = 2 if 'i64 0, i64 2)' in body else 0
            addresses.add((table, offset))
        assert addresses == {('first', 0), ('second', 0), ('first', 2), ('second', 2)}
        # NULL-bound optional stores are unreachable in these real bodies.
        # Both the specialized leaf and its callers retain a freshly checked
        # numeric graph, rather than losing it on the next preparation.
        assert all('store volatile i64' in body and
                   not re.search(r'(?:load|store)[^\n]*ptr null', body)
                   for _, body in bodies)
        for name in [name for name, _ in bodies] + [
                'constant_first', 'constant_second',
                'constant_first_offset', 'constant_second_offset']:
            header = next(line for line in text.splitlines()
                          if line.startswith('define') and '@' + name + '(' in line)
            assert '"ebpfos.numeric.graph"="numeric"' in header, header
        original = next(line for line in text.splitlines()
                        if line.startswith('define') and '@constant_step(' in line)
        assert original.count('ptr ') == 6
        again = args.out / 'constant-repeat-prepared'
        run('constant-repeat-prepare', [args.units.resolve(), '--prepare', '--input',
                                        prepared / 'linked.bc', '--out', again])
        repeated = run('constant-repeat-ir', ['llvm-dis-18', again / 'linked.bc', '-o', '-'])
        assert text.splitlines()[1:] == repeated.splitlines()[1:]
        base = run('constant-unprepared-ir', ['llvm-dis-18', bitcode, '-o', '-'])
        # Removing a constant-dead block must not leave its call in the
        # specialization worklist. Reuse the optional-output source branch.
        dead_call = '  %dead_optional_call = call i64 @constant_step(ptr %0, ptr %1, ptr %2, ptr %3, ptr @first, ptr null, i64 %6), !dbg !'
        dead_source = args.out / 'constant-dead-call.ll'
        changed, count = re.subn(r'(?m)^(  store volatile i64 [^\n]*ptr %5[^\n]*)$',
                                lambda match: dead_call + re.search(r'!dbg !(\d+)', match[0])[1] + '\n' + match[0], base, count=1)
        assert count == 1
        dead_source.write_text(changed)
        run('constant-dead-call-verify', ['opt-18', '-passes=verify', dead_source, '-disable-output'])
        dead_out = args.out / 'constant-dead-call-prepared'
        run('constant-dead-call-prepare', [args.units.resolve(), '--prepare', '--input', dead_source, '--out', dead_out])
        dead_ir = run('constant-dead-call-ir', ['llvm-dis-18', dead_out / 'linked.bc', '-o', '-'])
        dead_bodies = re.findall(r'(?ms)^define[^\n]*@(__ebpfos_constant_args_constant_step[^ (]*)[^\n]*\n(.*?)^}', dead_ir)
        assert len(dead_bodies) == 4 and all('%dead_optional_call' not in body for _, body in dead_bodies)
        assert 'ptr noundef nonnull @first' in base
        for invalid in ('poison', 'undef', 'inttoptr (i64 7 to ptr)'):
            label = invalid.split()[0]
            invalid_source = args.out / ('constant-' + label + '.ll')
            invalid_source.write_text(base.replace('ptr noundef nonnull @first',
                                                   'ptr ' + invalid, 1))
            invalid_out = args.out / ('constant-' + label + '-prepared')
            run('constant-' + label + '-verify', ['opt-18', '-passes=verify',
                                                 invalid_source, '-disable-output'])
            run('constant-' + label + '-prepare', [args.units.resolve(), '--prepare',
                                                   '--input', invalid_source, '--out', invalid_out])
            lowered = run('constant-' + label + '-ir', ['llvm-dis-18',
                                                       invalid_out / 'linked.bc', '-o', '-'])
            assert len(re.findall(r'^define[^\n]*@__ebpfos_constant_args_constant_step',
                                  lowered, re.MULTILINE)) == 3
            constant_cases[label] = dict(bound_bodies=3, invalid_address_not_bound=True)
    # Five pointer registers need no scalar packet when every scalar input
    # is fixed at the call. Keep two distinct values, narrow extension attrs,
    # a NULL-only six-pointer case, and an unfixed scalar tail separate.
    memory_fixture = fixture.with_name('memory_call_arguments.c')
    memory_source = memory_fixture.read_text()
    # This suite varies the fixed C interface. The shared fixture also has a
    # variadic interface; normalize only that signature before deriving cases.
    signature_start = memory_source.index('word seed,\n#ifdef VARIADIC_MEMORY_CONTROL')
    signature_end = memory_source.index('\n#endif', signature_start) + len('\n#endif')
    memory_source = (memory_source[:signature_start] + 'word seed,word flags) {' +
                     memory_source[signature_end:])
    five_register_cases = {}
    for variant in ('fixed', 'narrow', 'scalar-remains', 'missing-debug', 'null-six'):
        source = args.out / ('five-register-' + variant + '.c')
        text = memory_source
        if variant == 'narrow':
            text = text.replace('word seed,word flags) {',
                                'short seed,unsigned char flags) {', 1)
            text = text.replace('last,257,7);', 'last,-257,7);')
        if variant == 'scalar-remains':
            text = text.replace('last,seed,flags);', 'last,seed,7);')
        if variant == 'null-six':
            text = text.replace('word seed,word flags) {',
                'volatile word *optional) {\n  word seed=*a,flags=7;\n'
                '  if(optional)*optional ^= *b;', 1)
            text = text.replace('last,seed,flags);', 'last,0);')
        source.write_text(text)
        bitcode = source.with_suffix('.bc')
        macro = [] if variant in ('scalar-remains', 'null-six') else ['-DCONSTANT_FIVE_REGISTER_CONTROL']
        run('five-register-' + variant + '-source', ['clang-18', '-O2',
            '-g0' if variant == 'missing-debug' else '-g', *macro,
            '-emit-llvm', '-c', source, '-o', bitcode])
        prepared = args.out / ('five-register-' + variant + '-prepared')
        run('five-register-' + variant + '-prepare', [args.units.resolve(),
            '--prepare', '--input', bitcode, '--out', prepared])
        run('five-register-' + variant + '-verify', ['opt-18', '-passes=verify',
            prepared / 'linked.bc', '-disable-output'])
        text = run('five-register-' + variant + '-ir', ['llvm-dis-18',
            prepared / 'linked.bc', '-o', '-'])
        bodies = re.findall(r'(?ms)^define[^\n]*@(__ebpfos_(?:constant|null)_args_memory_apply[^ (]*)[^\n]*\n(.*?)^}', text)
        expected = 2 if variant in ('fixed', 'narrow') else 1 if variant == 'null-six' else 0
        assert len(bodies) == expected, (variant, bodies)
        for name, body in bodies:
            prototype = next(line for line in text.splitlines()
                if line.startswith('define') and '@' + name + '(' in line)
            assert prototype.count('ptr ') == 5 and prototype.count(',') == 4, prototype
            assert 'store volatile i64' in body and 'load volatile i64' in body
        assert re.search(r'^define[^\n]*@memory_apply\(', text, re.MULTILINE)
        if variant == 'fixed':
            again = args.out / 'five-register-repeat-prepared'
            run('five-register-repeat', [args.units.resolve(), '--prepare',
                '--input', prepared / 'linked.bc', '--out', again])
            repeated = run('five-register-repeat-ir', ['llvm-dis-18', again / 'linked.bc', '-o', '-'])
            assert text.splitlines()[1:] == repeated.splitlines()[1:]
        five_register_cases[variant] = dict(bound_bodies=expected)
    # A constant source function input is not a memory permission or a code
    # address carried through scalar storage. Retain its real calls, and keep
    # unavailable, weak, preemptable and dynamically loaded targets unbound.
    callback_source = memory_source.replace('word seed,word flags) {',
        'word seed,word flags,word (*callback)(word)) {', 1)
    callback_source = callback_source.replace(
        'return *a*17+*b*31+*c*47+*d*67+*e*127;',
        'return callback(*a*17+*b*31+*c*47+*d*67+*e*127);', 1)
    callback_source = callback_source.replace('last,257,7);', 'last,257,7,callback_first);')
    callback_source = callback_source.replace('last,513,3);', 'last,513,3,callback_second);')
    definitions = ('__attribute__((noinline)) word callback_first(word value) '
                   '{ return value*313+19; }\n'
                   '__attribute__((noinline)) word callback_second(word value) '
                   '{ return (value^0x9357UL)*719+37; }\n')
    function_cases = {}
    for variant in ('local', 'global', 'weak', 'preemptable', 'external', 'dynamic'):
        callbacks = definitions
        if variant == 'local':
            callbacks = callbacks.replace(' word callback_', ' static word callback_')
        if variant == 'weak':
            callbacks = callbacks.replace('(noinline)', '(noinline,weak)')
        if variant == 'external':
            callbacks = 'word callback_first(word);\nword callback_second(word);\n'
        text = '#define CONSTANT_FIVE_REGISTER_CONTROL\n' + callback_source.replace(
            'typedef unsigned long word;\n', 'typedef unsigned long word;\n' + callbacks)
        if variant == 'dynamic':
            text = text.replace('struct input {',
                'static word (*volatile callback_slot)(word)=callback_first;\nstruct input {')
            text = text.replace(',callback_first);', ',callback_slot);').replace(
                ',callback_second);', ',callback_slot);')
        source = args.out / ('function-address-' + variant + '.c')
        source.write_text(text)
        bitcode = source.with_suffix('.bc')
        # Clang can specialize constant callbacks before this pass, including
        # declaration-only targets. Keep this test's original callback slot.
        run('function-address-' + variant + '-source', ['clang-18', '-O2', '-g',
            '-mllvm', '-funcspec-max-iters=0',
            '-emit-llvm', '-c', source, '-o', bitcode])
        assembly = run('function-address-' + variant + '-source-ir',
                       ['llvm-dis-18', bitcode, '-o', '-'])
        assert '@memory_apply.specialized' not in assembly
        if variant == 'preemptable':
            assembly = re.sub(r'(define) dso_local([^\n]*@callback_(?:first|second)\()',
                              r'\1\2', assembly)
            path = source.with_suffix('.ll'); path.write_text(assembly)
            run('function-address-preemptable-source-assemble',
                ['llvm-as-18', path, '-o', bitcode])
        prepared = args.out / ('function-address-' + variant + '-prepared')
        run('function-address-' + variant + '-prepare', [args.units.resolve(),
            '--prepare', '--input', bitcode, '--out', prepared])
        run('function-address-' + variant + '-verify', ['opt-18', '-passes=verify',
            prepared / 'linked.bc', '-disable-output'])
        text = run('function-address-' + variant + '-ir',
                   ['llvm-dis-18', prepared / 'linked.bc', '-o', '-'])
        bodies = re.findall(r'(?ms)^define[^\n]*@(__ebpfos_constant_args_memory_apply[^ (]*)[^\n]*\n(.*?)^}', text)
        expected = 2 if variant in ('local', 'global') else 0
        assert len(bodies) == expected, (variant, bodies)
        for name, body in bodies:
            prototype = next(line for line in text.splitlines()
                if line.startswith('define') and '@' + name + '(' in line)
            assert prototype.count('ptr ') == 5 and prototype.count(',') == 4, prototype
            assert re.search(r'call[^\n]*@callback_(?:first|second)\(', body)
            assert 'store volatile i64' in body and 'load volatile i64' in body
        assert re.search(r'^define[^\n]*@memory_apply\(', text, re.MULTILINE)
        function_cases[variant] = dict(bound_bodies=expected)
    summary = dict(cases=summaries, constant_cases=constant_cases,
                   five_register_cases=five_register_cases,
                   function_address_cases=function_cases,
                   distinct_global_and_interior_addresses_preserved=True,
                   idempotent=True, original_interface_preserved=True,
                   source_parameter_indices_and_types_preserved=True, extracted_contract_retained=True,
                   linker_refuses_remaining_source_type_mismatch=True,
                   dynamic_binding_and_musttail_preserved=True, recursive_specialization_reused=True,
                   stock_admission_claim=False)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
