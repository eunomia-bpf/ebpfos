#!/usr/bin/env python3
"""C++ compiled collection closure and ordering with actual Clang/BTF files."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'btf-versions', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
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
        (work / 'image.c').write_text('__attribute__((noinline)) long foo(long x) { return x + 7; }\nlong root(long x) { return foo(x) + 3; }\n')
        run('clang', '-g', '-O1', '-c', work / 'image.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
        types = json.loads((work / 'types.json').read_text())

        def interface(symbol):
            return {'symbol': symbol, 'btf': types['functions'][symbol]}

        manifest = {'components': [
            {'id': 'a-caller', 'member_functions': ['root'], 'exports': [interface('root')], 'imports': [interface('foo')]},
            {'id': 'z-callee', 'member_functions': ['foo'], 'exports': [interface('foo')], 'imports': []}]}
        for symbol, body in (('foo', 'return x + 7;'), ('root', 'return foo(x) + 3;')):
            code = f'extern long foo(long);\n__attribute__((noinline, btf_decl_tag("ebpfos.component.typed_entry"))) long typed_{symbol}(long x) {{ {body} }}\n'
            code += f'__attribute__((section("fentry/{symbol}"),used)) int admission_{symbol}(unsigned long long *ctx) {{ return typed_{symbol}(ctx[0]); }}\n'
            (work / (symbol + '.c')).write_text(code)
            run('clang', '-target', 'bpf', '-g', '-O1', '-c', work / (symbol + '.c'), '-o', work / (symbol + '.o'))
            (work / (symbol + '-pairs.tsv')).write_text('symbol\tentry\ttyped_entry\n' +
                f'{symbol}\tadmission_{symbol}\ttyped_{symbol}\n')
            (work / (symbol + '-inventory.tsv')).write_text('function\n' + symbol + '\n')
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
        collection = plan['linked_collection']
        assert collection['dependency_order'] == [
            {'components': ['z-callee'], 'stubs_first': False},
            {'components': ['a-caller'], 'stubs_first': False}]
        assert all(row['export_check']['exports'] == 1 for row in collection['components'])
        assert collection['components'][0]['object'] == str(work / 'root.o')
        assert plan['replacement_importers']['z-callee'] == ['a-caller']
        assert not plan['native_candidates']
        entries.write_text(header + callee + caller)
        assert resolve()['linked_collection'] == collection  # Input order is irrelevant.
        entries.write_text(header + caller)
        resolve(reason='linked collection missing component dependency: a-caller -> z-callee')
        entries.write_text(header + caller + caller)
        resolve(reason='unknown or duplicate linked component: a-caller')
        entries.write_text(header + caller + callee)
        stale = copy.deepcopy(manifest)
        stale['components'][0]['imports'][0]['btf'][0]['prototype'] = 'wrong'
        resolve(stale, 'linked collection import refused: foo:')
        (work / 'foo-pairs.tsv').write_text('symbol\tentry\ttyped_entry\nfoo\tadmission_foo\tmissing\n')
        resolve(reason='linked export lacks global function BTF: missing')
        (work / 'foo-pairs.tsv').write_text('symbol\tentry\ttyped_entry\nfoo\tadmission_foo\ttyped_foo\n')
        cyclic = copy.deepcopy(manifest)
        cyclic['components'][1]['imports'] = [interface('root')]
        assert resolve(cyclic)['linked_collection']['dependency_order'] == [
            {'components': ['a-caller', 'z-callee'], 'stubs_first': True}]
        # Native candidates remain an explicit counted-U requirement in the plan.
        native = copy.deepcopy(manifest)
        native['components'][0]['imports'].append({'symbol': 'outside', 'btf': []})
        assert resolve(native)['native_candidates'][0]['kind'] == 'native_candidate_requires_counted_U_binding'
        (args.out / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    print('LK_COLLECTION_HOST_PASS actual compiled BTF, reversed-input dependency order, SCC stub-first schedule, missing dependency and contract refusals; no runtime binding/execution')


if __name__ == '__main__':
    main()
