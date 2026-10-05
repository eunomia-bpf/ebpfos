#!/usr/bin/env python3
"""Actual per-unit same-tag BTF records must be checked through each signature."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'before', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    def compile(name, source, native=False):
        (work / (name + '.c')).write_text(source)
        shutil.copy2(work / (name + '.c'), out / (name + '.c'))
        if native:
            run('clang', '-g', '-O1', '-c', work / (name + '.c'), '-o', work / (name + '.o'))
            run('pahole', '-J', work / (name + '.o'))
            shutil.copy2(work / (name + '.o'), out / (name + '.o'))
        else:
            run('clang', '-target', 'bpf', '-g', '-O1', '-emit-llvm', '-c',
                work / (name + '.c'), '-o', work / (name + '.bc'))

    shape = 'struct object { long value; };\n'
    other = 'struct object { long prefix; long value; };\n'
    compile('image', shape + 'long foo(struct object *p) { return p->value; }', native=True)
    run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'image-types.json')
    image = json.loads((work / 'image-types.json').read_text())
    contract = {'components': [{'id': 'selected', 'member_functions': ['foo', 'private_member'],
                               'exports': [{'symbol': 'foo', 'btf': image['functions']['foo']}],
                               'imports': []}]}
    pairs = work / 'pairs.tsv'
    pairs.write_text('symbol\tentry\ttyped_entry\nfoo\troot\ttyped\n')
    manifest = work / 'manifest.json'
    manifest.write_text(json.dumps(contract))
    (out / 'export-manifest.json').write_text(json.dumps(contract, indent=2) + '\n')
    # Different C translation units legitimately use the same tag spelling.
    # Both helpers are reachable; the unrelated record is not stripped or renamed.
    compile('private', other + '''
__attribute__((noinline,optnone)) static long other_member(struct object *p) { return p->value; }
__attribute__((noinline)) long private_member(void) {
    struct object local = {1, 9}; return other_member(&local);
}
''')
    marker = '__attribute__((btf_decl_tag("ebpfos.component.typed_entry"), noinline)) '
    root = '''
extern long private_member(void);
__attribute__((section("syscall"),used)) int root(void *ctx) {
    struct object local = {7}; return typed(&local) + private_member();
}
const char lk_license[] __attribute__((section("license"),used)) = "GPL";
'''
    compile('selected', shape + marker + 'long typed(struct object *p) { return p->value; }\n' + root)
    run('llvm-link', work / 'selected.bc', work / 'private.bc', '-o', work / 'linked.bc')
    frozen = (work / 'linked.bc').read_bytes()
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', out / 'linked.o')
    executable = (out / 'linked.o').read_bytes()
    run(args.btf_versions.resolve(), '--btf', out / 'linked.o', '--out', out / 'object-types.json')
    types = json.loads((out / 'object-types.json').read_text())
    assert types['functions']['typed'][0]['type_versions']['object'] is None
    assert len({x['version'] for x in types['type_versions']['object']}) == 2
    common = ['--manifest', manifest, '--component', 'selected', '--linked-object', out / 'linked.o',
              '--entry-pairs', pairs, '--image-btf', work / 'image.o', '--plan-out', out / 'checked.json']
    before = run(args.before.resolve(), *common, ok=False)
    assert before.returncode and 'unknown interface type version' in before.stderr, before.stderr
    run(args.linker.resolve(), *common)
    report = json.loads((out / 'checked.json').read_text())
    assert report['linked_object_check']['exports'] == 1
    shutil.copy2(out / 'checked.json', out / 'matching-checked.json')
    assert (out / 'linked.o').read_bytes() == executable
    # A hash belonging to an unrelated record cannot authorize the used one.
    unused_hash = next(x['version'] for x in types['type_versions']['object']
                       if x['version'] != image['functions']['foo'][0]['type_versions']['object'])
    bad = copy.deepcopy(contract)
    bad['components'][0]['exports'][0]['btf'][0]['type_versions']['object'] = unused_hash
    manifest.write_text(json.dumps(bad))
    refusal = run(args.linker.resolve(), *common, ok=False)
    assert refusal.returncode and 'loading image interface type version mismatch' in refusal.stderr
    # Swapping which actual record the export references must still refuse,
    # even though the correct record remains elsewhere in the same object.
    compile('changed', other + marker + 'long typed(struct object *p) { return p->value; }\n' + root)
    compile('good-private', shape + '''
__attribute__((noinline,optnone)) static long other_member(struct object *p) { return p->value; }
__attribute__((noinline)) long private_member(void) {
    struct object local = {9}; return other_member(&local);
}
''')
    run('llvm-link', work / 'changed.bc', work / 'good-private.bc', '-o', work / 'changed-linked.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'changed-linked.bc', '-o', work / 'changed.o')
    manifest.write_text(json.dumps(contract))
    changed = [work / 'changed.o' if str(x) == str(out / 'linked.o') else x for x in common]
    refusal = run(args.linker.resolve(), *changed, ok=False)
    assert refusal.returncode and 'changed or missing layout: object' in refusal.stderr, refusal.stderr
    # Apply the same rule to represented component imports while the caller's
    # exported scalar ABI remains unchanged. The outside call stays an extern;
    # these are contract controls, not an installed L1 binding.
    compile('image-import', shape + 'long foo(struct object *p) { return p->value; }\n'
            'long consumer(void) { return 16; }\n', native=True)
    run(args.btf_versions.resolve(), '--btf', work / 'image-import.o', '--out', work / 'import-types.json')
    imports = json.loads((work / 'import-types.json').read_text())['functions']
    collection = copy.deepcopy(contract)
    collection['components'].append({'id': 'caller', 'member_functions': ['consumer', 'private_member'],
                                    'exports': [{'symbol': 'consumer', 'btf': imports['consumer']}],
                                    'imports': [{'symbol': 'foo', 'btf': imports['foo']}]})
    manifest.write_text(json.dumps(collection))
    (out / 'import-manifest.json').write_text(json.dumps(collection, indent=2) + '\n')
    pairs.write_text('symbol\tentry\ttyped_entry\nconsumer\troot\ttyped\n')
    importer = '''
extern long foo(struct object *);
extern long private_member(void);
''' + marker + '''long typed(void) {
    struct object local = {7}; return foo(&local) + private_member();
}
__attribute__((section("syscall"),used)) int root(void *ctx) { return typed(); }
const char lk_license[] __attribute__((section("license"),used)) = "GPL";
'''
    import_command = ['--manifest', manifest, '--component', 'caller', '--linked-object', out / 'importer.o',
                      '--entry-pairs', pairs, '--image-btf', work / 'image-import.o', '--plan-out', out / 'import-checked.json']
    for name, definition, private in [('importer', shape, 'private'),
                                      ('changed-importer', other, 'good-private')]:
        compile(name, definition + importer)
        run('llvm-link', work / (name + '.bc'), work / (private + '.bc'), '-o', work / (name + '-linked.bc'))
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (name + '-linked.bc'), '-o', out / (name + '.o'))
        command = [out / (name + '.o') if str(x) == str(out / 'importer.o') else x for x in import_command]
        if name == 'importer':
            before = run(args.before.resolve(), *command, ok=False)
            assert before.returncode and 'actual linked import interface type version mismatch: foo' in before.stderr
            run(args.linker.resolve(), *command)
            check = json.loads((out / 'import-checked.json').read_text())['linked_object_check']
            assert check['component_import_symbols'] == ['foo']
        else:
            refusal = run(args.linker.resolve(), *command, ok=False)
            assert refusal.returncode and 'actual linked import interface type version mismatch: foo' in refusal.stderr
    assert (work / 'linked.bc').read_bytes() == frozen
    assert (out / 'linked.o').read_bytes() == executable
    (out / 'inventory.tsv').write_text('function\nroot\ntyped\nprivate_member\nother_member\n')
    (out / 'test-returns.tsv').write_text('root 16\n')
    (out / 'summary.json').write_text(json.dumps(dict(
        unrelated_record_preserved=True, used_record_mismatch_refused=True,
        object_and_cache_unchanged=True, programs_loaded=0, admitted_functions=0,
        per_call_cost_ns=None, composed_count=0, execution='not_run'), indent=2) + '\n')
    print('LK_INTERFACE_RECORDS_HOST_PASS signature-referenced export/import layouts; unrelated same-tag record preserved; changed used layout and stale manifest refused; ELF/cache unchanged; KVM unmeasured')


if __name__ == '__main__':
    main()
