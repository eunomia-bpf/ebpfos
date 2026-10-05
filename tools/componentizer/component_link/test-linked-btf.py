#!/usr/bin/env python3
"""Actual compiled export/image/manifest BTF controls; host diagnostics only."""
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

    with tempfile.TemporaryDirectory(prefix='lk-linked-btf-') as directory:
        work = Path(directory)

        def native(code):
            (work / 'image.c').write_text(code)
            run('clang', '-g', '-O1', '-c', work / 'image.c', '-o', work / 'image.o')
            run('pahole', '-J', work / 'image.o')
            run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
            types = json.loads((work / 'types.json').read_text())
            return {'components': [{'id': 'selected', 'member_functions': ['foo', 'private'],
                'exports': [{'symbol': 'foo', 'btf': types['functions']['foo']}], 'imports': []}]}

        def compiled(code, pointer=False, tagged=True):
            argument = '(struct object *)ctx[0]' if pointer else 'ctx[0]'
            marker = '__attribute__((btf_decl_tag("ebpfos.component.typed_entry")))' if tagged else ''
            source = '#define EXPORT_TAG ' + marker + '\n' + code + '\n__attribute__((section("fentry/foo"), used)) int admission(unsigned long long *ctx) { return typed(' + argument + '); }\n'
            (work / 'linked.c').write_text(source)
            run('clang', '-target', 'bpf', '-g', '-O1', '-c', work / 'linked.c', '-o', work / 'linked.o')

        pairs = work / 'pairs.tsv'
        pairs.write_text('symbol\tentry\ttyped_entry\nfoo\tadmission\ttyped\n')
        manifest = work / 'manifest.json'
        command = [args.linker.resolve(), '--manifest', manifest, '--component', 'selected',
            '--linked-object', work / 'linked.o', '--entry-pairs', pairs,
            '--image-btf', work / 'image.o', '--plan-out', work / 'checked.json']

        def check(value, reason=None):
            manifest.write_text(json.dumps(value))
            result = run(*command, ok=reason is None)
            if reason:
                assert result.returncode and reason in result.stderr, result.stderr
            else:
                report = json.loads((work / 'checked.json').read_text())
                assert report['linked_object_check']['exports'] == 1
                assert report['linked_object_check']['component'] == 'selected'

        scalar = native('long foo(long x) { return x + 7; }')
        compiled('EXPORT_TAG __attribute__((noinline)) long typed(long x) { return x + 7; }')
        check(scalar)
        (args.out / 'scalar-checked.json').write_text((work / 'checked.json').read_text())
        executable = (work / 'linked.o').read_bytes()
        check(scalar)
        assert (work / 'linked.o').read_bytes() == executable
        compiled('EXPORT_TAG __attribute__((noinline)) long typed(long x) { return x + 7; }', tagged=False)
        check(scalar, 'linked typed export lacks publication marker: typed')
        compiled('EXPORT_TAG __attribute__((noinline)) int typed(long x) { return x + 7; }')
        check(scalar, 'actual linked export BTF function type mismatch: foo')
        compiled('EXPORT_TAG __attribute__((noinline)) unsigned long typed(long x) { return x + 7; }')
        check(scalar, 'actual linked export BTF function type mismatch: foo')
        compiled('EXPORT_TAG __attribute__((noinline)) static long typed(long x) { return x + 7; }')
        check(scalar, 'linked export lacks global function BTF: typed')
        pairs.write_text('symbol\tentry\ttyped_entry\tentry_mode\nfoo\tadmission\ttyped\ttyped-pointer-context\n')
        check(scalar, 'linked pointer context requires struct-pointer result: foo')
        pairs.write_text('symbol\tentry\ttyped_entry\nfoo\tadmission\ttyped\n')
        compiled('EXPORT_TAG __attribute__((noinline)) long typed(long x) { return x + 7; }')
        bad = copy.deepcopy(scalar)
        bad['components'][0]['exports'][0]['btf'][0]['prototype'] = 'wrong'
        check(bad, 'loading image BTF function type mismatch')
        pairs.write_text('symbol\tentry\ttyped_entry\nfoo\tadmission\tmissing\n')
        check(scalar, 'linked export lacks global function BTF: missing')
        pairs.write_text('symbol\tentry\ttyped_entry\nfoo\tadmission\ttyped\nfoo\tadmission\ttyped\n')
        check(scalar, 'invalid or duplicate entry pair')
        pairs.write_text('symbol\tentry\ttyped_entry\nfoo\tadmission\ttyped\nprivate\tother\tother_typed\n')
        check(scalar, 'entry pair outside component exports')
        pairs.write_text('symbol\tentry\ttyped_entry\nfoo\tadmission\ttyped\n')
        shape = 'struct object { long first; long second; };\n'
        pointer = native(shape + 'long foo(struct object *p) { return p->first; }')
        compiled(shape + 'EXPORT_TAG __attribute__((noinline)) long typed(struct object *p) { return p->first; }', pointer=True)
        check(pointer)
        changed = 'struct object { long added; long first; long second; };\n'
        compiled(changed + 'EXPORT_TAG __attribute__((noinline)) long typed(struct object *p) { return p->first; }', pointer=True)
        check(pointer, 'actual linked export interface type version mismatch: foo')
        (args.out / 'manifest.json').write_text(json.dumps(pointer, indent=2) + '\n')
    print('LK_LINKED_BTF_HOST_PASS actual ELF/image prototypes and layout versions; scalar width/signedness, static/missing export and stale contracts refused; object unchanged; KVM unmeasured')


if __name__ == '__main__':
    main()
