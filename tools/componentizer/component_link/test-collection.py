#!/usr/bin/env python3
"""C++ compiled collection closure and ordering with actual Clang/BTF files."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'btf-versions', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path, help='previous linker for the unused-import refusal reproducer')
    parser.add_argument('--before-extern', type=Path, help='previous linker for absent/refused and local-member import reproducers')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-collection-') as directory:
        work = Path(directory)
        (work / 'image.c').write_text('__attribute__((noinline)) long foo(long x) { return x + 7; }\nlong root(long x) { return foo(x) + 3; }\nlong unused(long x) { return x; }\n')
        run('clang', '-g', '-O1', '-c', work / 'image.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
        types = json.loads((work / 'types.json').read_text())

        def interface(symbol):
            return {'symbol': symbol, 'btf': types['functions'][symbol]}

        manifest = {'components': [
            {'id': 'a-caller', 'member_functions': ['root'], 'exports': [interface('root')], 'imports': [interface('foo')]},
            {'id': 'z-callee', 'member_functions': ['foo'], 'exports': [interface('foo')], 'imports': []}]}
        def compiled(symbol, body, argument='long', shape='', parameter='long x', entry_argument='ctx[0]', capture=None, definition=''):
            declaration = '' if definition else f'extern long foo({argument});\n'
            code = shape + declaration + definition + f'\n__attribute__((noinline, btf_decl_tag("ebpfos.component.typed_entry"))) long typed_{symbol}({parameter}) {{ {body} }}\n'
            code += f'__attribute__((section("fentry/{symbol}"),used)) int admission_{symbol}(unsigned long long *ctx) {{ return typed_{symbol}({entry_argument}); }}\n'
            (work / (symbol + '.c')).write_text(code)
            run('clang', '-target', 'bpf', '-g', '-O1', '-c', work / (symbol + '.c'), '-o', work / (symbol + '.o'))
            if capture:
                for suffix in ('.c', '.o'):
                    shutil.copy2(work / (symbol + suffix), args.out / (capture + suffix))
            (work / (symbol + '-pairs.tsv')).write_text('symbol\tentry\ttyped_entry\n' +
                f'{symbol}\tadmission_{symbol}\ttyped_{symbol}\n')
            (work / (symbol + '-inventory.tsv')).write_text('function\n' + symbol + '\n')
        compiled('foo', 'return x + 7;', capture='matching-exporter')
        compiled('root', 'return foo(x) + 3;', capture='matching-caller')
        entries = work / 'components.tsv'
        header = 'component\tobject\tentry_pairs\tinventory\n'
        caller = 'a-caller\troot.o\troot-pairs.tsv\troot-inventory.tsv\n'
        callee = 'z-callee\tfoo.o\tfoo-pairs.tsv\tfoo-inventory.tsv\n'
        entries.write_text(header + caller + callee)
        source, output = work / 'manifest.json', work / 'plan.json'
        command = [args.linker.resolve(), '--manifest', source, '--linked-components', entries,
                   '--image-btf', work / 'image.o', '--plan-out', output]

        def resolve(value=manifest, reason=None):
            source.write_text(json.dumps(value))
            result = run(*command, ok=reason is None)
            if reason:
                assert result.returncode and reason in result.stderr, result.stderr
                return None
            return json.loads(output.read_text())

        plan = resolve()
        (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        shutil.copy2(work / 'image.o', args.out / 'image.o')
        collection = plan['linked_collection']
        assert collection['dependency_order'] == [
            {'components': ['z-callee'], 'stubs_first': False},
            {'components': ['a-caller'], 'stubs_first': False}]
        assert all(row['export_check']['exports'] == 1 for row in collection['components'])
        assert {row['id']: row['export_check']['component_imports'] for row in collection['components']} == {
            'a-caller': 1, 'z-callee': 0}
        assert collection['components'][0]['object'] == str(work / 'root.o')
        assert plan['replacement_importers']['z-callee'] == ['a-caller']
        assert not plan['native_candidates']
        subset = copy.deepcopy(manifest)
        subset['components'][0]['imports'].append(interface('unused'))
        subset['components'].append({'id': 'unused-component', 'member_functions': ['unused'],
                                     'exports': [interface('unused')], 'imports': []})
        if args.before:
            source.write_text(json.dumps(subset))
            old = run(args.before.resolve(), *command[1:], ok=False)
            assert old.returncode and 'linked collection missing component dependency: a-caller -> unused-component' in old.stderr, old.stderr
        subset_plan = resolve(subset)
        assert subset_plan['linked_collection'] == collection
        (args.out / 'subset-plan.json').write_text(json.dumps(subset_plan, indent=2) + '\n')
        # A refused contract outside this compiled subset remains a manifest
        # diagnostic. It must not prevent loading a caller that has no such edge.
        refused_subset = copy.deepcopy(subset)
        refused_subset['components'][0]['imports'][-1]['btf'][0]['prototype'] = 'wrong'
        if args.before_extern:
            source.write_text(json.dumps(refused_subset))
            old = run(args.before_extern.resolve(), *command[1:], ok=False)
            assert old.returncode and 'linked collection import refused: unused:' in old.stderr, old.stderr
        refused_subset_plan = resolve(refused_subset)
        assert refused_subset_plan['linked_collection'] == collection
        assert any(row['symbol'] == 'unused' for row in refused_subset_plan['refused_bindings'])
        (args.out / 'refused-subset-plan.json').write_text(json.dumps(refused_subset_plan, indent=2) + '\n')
        (args.out / 'refused-subset-manifest.json').write_text(json.dumps(refused_subset, indent=2) + '\n')
        # A copied local member is a subprogram, not another component import.
        # Use a real non-inlined body so its defined FUNC BTF is retained.
        private = copy.deepcopy(manifest)
        private['components'][0]['member_functions'].append('foo')
        compiled('root', 'return foo(x) + 3;', definition='__attribute__((noinline)) long foo(long x) { return x + 7; }',
                 capture='local-member-caller')
        entries.write_text(header + caller)
        if args.before_extern:
            source.write_text(json.dumps(private))
            old = run(args.before_extern.resolve(), *command[1:], ok=False)
            assert old.returncode and 'linked collection missing component dependency: a-caller -> z-callee' in old.stderr, old.stderr
        private_plan = resolve(private)
        assert private_plan['linked_collection']['components'][0]['export_check']['component_import_symbols'] == []
        assert private_plan['linked_collection']['dependency_order'] == [{'components': ['a-caller'], 'stubs_first': False}]
        (args.out / 'local-member-plan.json').write_text(json.dumps(private_plan, indent=2) + '\n')
        (args.out / 'local-member-manifest.json').write_text(json.dumps(private, indent=2) + '\n')
        compiled('root', 'return foo(x) + 3;', definition='__attribute__((noinline)) static long foo(long x) { return x + 7; }',
                 capture='static-member-caller')
        assert resolve(private)['linked_collection'] == private_plan['linked_collection']
        private['components'][0]['imports'][0]['btf'][0]['prototype'] = 'wrong'
        assert resolve(private)['linked_collection'] == private_plan['linked_collection']
        compiled('root', 'return foo(x) + 3;')
        entries.write_text(header + caller + callee)
        assert collection['components'][0]['export_check']['component_import_symbols'] == ['foo']
        assert collection['components'][1]['export_check']['component_import_symbols'] == []
        # The manifest still advertises foo(long), but a stale actual caller
        # may truncate that argument. Export checks alone cannot catch this.
        compiled('root', 'return foo(x) + 3;', argument='int', capture='stale-width')
        resolve(reason='actual linked import BTF function type mismatch: foo')
        compiled('root', 'return foo(x) + 3;')
        entries.write_text(header + callee + caller)
        assert resolve()['linked_collection'] == collection  # Input order is irrelevant.
        entries.write_text(header + caller)
        resolve(reason='linked collection missing component dependency: a-caller -> z-callee')
        entries.write_text(header + caller + caller)
        resolve(reason='unknown or duplicate linked component: a-caller')
        entries.write_text(header + caller + callee)
        stale = copy.deepcopy(manifest)
        stale['components'][0]['imports'][0]['btf'][0]['prototype'] = 'wrong'
        resolve(stale, 'actual linked import refused: foo:')
        # Standalone object checking used to return success despite a refused
        # represented import, since the early refusal was collection-only.
        single = [args.linker.resolve(), '--manifest', source, '--component', 'a-caller',
                  '--linked-object', work / 'root.o', '--entry-pairs', work / 'root-pairs.tsv',
                  '--image-btf', work / 'image.o', '--plan-out', output]
        if args.before_extern:
            old = run(args.before_extern.resolve(), *single[1:])
            old_plan = json.loads(output.read_text())
            assert any(row['symbol'] == 'foo' for row in old_plan['refused_bindings'])
            (args.out / 'before-stale-single-plan.json').write_text(json.dumps(old_plan, indent=2) + '\n')
        failure = run(*single, ok=False)
        assert failure.returncode and 'actual linked import refused: foo:' in failure.stderr, failure.stderr
        source.write_text(json.dumps(refused_subset))
        run(*single)
        assert json.loads(output.read_text())['linked_object_check']['component_import_symbols'] == ['foo']
        (work / 'foo-pairs.tsv').write_text('symbol\tentry\ttyped_entry\nfoo\tadmission_foo\tmissing\n')
        resolve(reason='linked export lacks global function BTF: missing')
        (work / 'foo-pairs.tsv').write_text('symbol\tentry\ttyped_entry\nfoo\tadmission_foo\ttyped_foo\n')
        cyclic = copy.deepcopy(manifest)
        cyclic['components'][1]['imports'] = [interface('root')]
        # A manifest-only reverse edge is not a cycle in the actual objects.
        manifest_cycle = resolve(cyclic)
        assert manifest_cycle['linked_collection']['dependency_order'] == collection['dependency_order']
        (args.out / 'manifest-cycle-plan.json').write_text(json.dumps(manifest_cycle, indent=2) + '\n')
        compiled('foo', 'extern long root(long); return root(x) + 7;', capture='actual-cycle-exporter')
        actual_cycle = resolve(cyclic)
        assert actual_cycle['linked_collection']['dependency_order'] == [
            {'components': ['a-caller', 'z-callee'], 'stubs_first': True}]
        (args.out / 'actual-cycle-plan.json').write_text(json.dumps(actual_cycle, indent=2) + '\n')
        compiled('foo', 'return x + 7;')
        # Native candidates remain an explicit counted-U requirement in the plan.
        native = copy.deepcopy(manifest)
        native['components'][0]['imports'].append({'symbol': 'outside', 'btf': []})
        assert resolve(native)['native_candidates'][0]['kind'] == 'native_candidate_requires_counted_U_binding'
        # Keep the caller's exported scalar ABI unchanged while its import's
        # pointee layout drifts. Only the actual import-version check sees it.
        shape = 'struct object { long first; long second; };\n'
        (work / 'image.c').write_text(shape +
            'long foo(struct object *p) { return p->first; }\nlong root(long x) { return foo((struct object *)x) + 3; }\n')
        run('clang', '-g', '-O1', '-c', work / 'image.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
        types = json.loads((work / 'types.json').read_text())
        layout = copy.deepcopy(manifest)
        layout['components'][0]['exports'] = [interface('root')]
        layout['components'][0]['imports'] = [interface('foo')]
        layout['components'][1]['exports'] = [interface('foo')]
        compiled('foo', 'return p->first;', argument='struct object *', shape=shape,
                 parameter='struct object *p', entry_argument='(struct object *)ctx[0]')
        compiled('root', 'return foo((struct object *)x) + 3;', argument='struct object *', shape=shape)
        assert resolve(layout)['linked_collection']['components'][0]['export_check']['component_imports'] == 1
        changed = 'struct object { long added; long first; long second; };\n'
        compiled('root', 'return foo((struct object *)x) + 3;', argument='struct object *', shape=changed,
                 capture='stale-layout')
        resolve(layout, 'actual linked import interface type version mismatch: foo')
        (args.out / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    print('LK_COLLECTION_HOST_PASS actual extern import BTF, absent refused imports and local members omitted, stale caller width/layout refused, represented-import dependency order, actual SCC stub-first schedule, missing dependency and contract refusals; no runtime binding/execution')


if __name__ == '__main__':
    main()
