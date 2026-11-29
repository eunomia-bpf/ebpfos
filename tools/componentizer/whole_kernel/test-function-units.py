#!/usr/bin/env python3
"""Per-function/source-closure extraction and compiled linking; host only."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import tempfile
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from functools import partial
from tools.common import run_logged

SOURCE = '''
__attribute__((noinline)) long leaf(long x) { return x * 3 + 7; }
extern long alternate(long) __attribute__((alias("leaf")));
__attribute__((noinline)) long middle(long x) { return alternate(x) - 2; }
__attribute__((noinline)) long root(long x) { return middle(x) + leaf(x + 1); }
'''
DRIVER = '''
extern long root(long);
int main(void) {
  for (long x = -100; x <= 100; ++x) if (root(x) != 6*x+15) return 1;
  return 0;
}
'''


def source_import_controls(linker,out):
    logs=[]
    run=partial(run_logged,commands=logs,text_record=True,text=True,check=__debug__,failure=lambda result,label,expected:AssertionError(logs[-1]))
    # Source-only cross-TU providers must not remain unavailable Native
    # imports; actual Native imports retain their existing boundary.
    providers=out/'source-providers';providers.mkdir(parents=True,exist_ok=True)
    (providers/'caller.ll').write_text('''target triple = "bpfel-unknown-none"
declare i64 @source_only(i64) section ".ksyms"
declare i64 @native_kept(i64) section ".ksyms"
declare i64 @variadic(i1 zeroext, ...)
define i64 @caller(i64 %x) {
 %a = call i64 @source_only(i64 %x)
 %b = call i64 @native_kept(i64 %a)
 %c = call i64 (i1, ...) @variadic(i1 zeroext true, i64 %b)
 ret i64 %c
}
''')
    bodies={'source_only':'define i64 @source_only(i64 %x) { ret i64 %x }',
            'native_kept':'define i64 @native_kept(i64 %x) { ret i64 %x }',
            'variadic':'define i64 @variadic(i1 %flag, ...) { ret i64 7 }'}
    for name,body in bodies.items():
        (providers/(name+'.ll')).write_text('target triple = "bpfel-unknown-none"\n'+body+'\n')
    for name in ('caller',*bodies):
        run(['llvm-as',providers/(name+'.ll'),'-o',providers/(name+'.bc')],record=out/'commands.log')
    (providers/'units.tsv').write_text('function\tunit\n'+''.join(
        name+'\t'+str(providers/(name+'.bc'))+'\n'for name in ('caller',*bodies)))
    (providers/'members').write_text('caller\nsource_only\nnative_kept\nvariadic\n')
    (providers/'native-symbols').write_text('native_kept\n')
    report=run([linker.resolve(),'--units',providers/'units.tsv','--compiled-units',
        '--members',providers/'members','--entry','caller','--native-symbols',providers/'native-symbols',
        '--out',providers/'linked.bc','--graph',providers/'calls.tsv'],record=out/'commands.log').stdout
    text=run(['llvm-dis',providers/'linked.bc','-o','-'],record=out/'commands.log').stdout
    assert 'source_only_import source_only' in report
    assert 'call i64 @source_only('in text and 'call i64 @native_kept___ebpfos_link_import('in text
    assert 'compiled_argument_extensions variadic attributes=1' in report
    print('SOURCE_IMPORT_CONTROL_PASS actual Native boundary, Source-only provider, variadic fixed-prefix extension')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('splitter', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--source-imports-only',action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.source_imports_only:
        source_import_controls(args.linker,args.out);return
    logs = []

    run = partial(run_logged, commands=logs, text_record=True, text=True, check=__debug__, failure=lambda result, label, expected: AssertionError(logs[-1]))

    with tempfile.TemporaryDirectory(prefix='function-units-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        (work / 'driver.c').write_text(DRIVER)
        run(['clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc'], record=args.out / 'commands.log').stdout
        run(['clang', work / 'driver.c', work / 'source.bc', '-o', work / 'oracle'], record=args.out / 'commands.log').stdout
        run([work / 'oracle'], record=args.out / 'commands.log').stdout
        command = [args.splitter.resolve(), '--input', work / 'source.bc']
        run([*command, '--out', work / 'units'], record=args.out / 'commands.log').stdout
        rows = list(csv.DictReader((work / 'units/functions.tsv').open(), delimiter='\t'))
        ids = {row['function']: row['id'] for row in rows}
        assert set(ids) == {'leaf', 'middle', 'root'}
        for row in rows:
            assert row['closure_defs'] == '1'
            listing = run(['llvm-dis', row['unit'], '-o', '-'], record=args.out / 'commands.log').stdout
            assert listing.count('define ') == 1
            run(['opt', '-passes=verify', row['unit'], '-disable-output'], record=args.out / 'commands.log').stdout
        middle = next(row for row in rows if row['function'] == 'middle')
        assert middle['internal_callees'] == ids['leaf']
        (work / 'members').write_text('leaf\nmiddle\nroot\n')
        run([args.linker.resolve(), '--units', work / 'units/functions.tsv', '--members', work / 'members', '--out', work / 'linked.bc', '--graph', work / 'calls.tsv'], record=args.out / 'commands.log').stdout
        graph = list(csv.DictReader((work / 'calls.tsv').open(), delimiter='\t'))
        assert len(graph) == 3 and all(row['kind'] == 'compiled_direct' for row in graph)
        run(['clang', work / 'driver.c', work / 'linked.bc', '-o', work / 'linked'], record=args.out / 'commands.log').stdout
        run([work / 'linked'], record=args.out / 'commands.log').stdout
        run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'linked.o'], record=args.out / 'commands.log').stdout
        # Native startup and kernel units can retain different address models
        # after successful BPF emission. Their BPF composition shares one.
        for name, model, body in (
                ('model_root', 2, 'declare i64 @model_leaf(i64)\n'
                 'define i64 @model_root(i64 %x) { %v = call i64 @model_leaf(i64 %x) ret i64 %v }'),
                ('model_leaf', 1, 'define i64 @model_leaf(i64 %x) { %v = add i64 %x, 7 ret i64 %v }')):
            (work/(name+'.ll')).write_text('target triple = "bpfel"\n'+body+'\n'
                '!llvm.module.flags = !{!0}\n'
                '!0 = !{i32 1, !"Code Model", i32 '+str(model)+'}\n')
            run(['llvm-as', work / (name + '.ll'), '-o', work / (name + '.bc')], record=args.out / 'commands.log').stdout
        (work/'models.tsv').write_text('function\tunit\n'+''.join(
            name+'\t'+str(work/(name+'.bc'))+'\n' for name in ('model_root', 'model_leaf')))
        (work/'models.members').write_text('model_root\nmodel_leaf\n')
        run([args.linker.resolve(), '--units', work / 'models.tsv', '--compiled-units', '--members', work / 'models.members', '--entry', 'model_root', '--out', work / 'models.bc', '--graph', work / 'models.calls.tsv'], record=args.out / 'commands.log').stdout
        run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'models.bc', '-o', work / 'models.o'], record=args.out / 'commands.log').stdout
        (work / 'selection').write_text(ids['root'] + '\n')
        run([*command, '--out', work / 'closure', '--closure', '--selection-file', work / 'selection'], record=args.out / 'commands.log').stdout
        closure = next(row for row in csv.DictReader((work / 'closure/functions.tsv').open(), delimiter='\t')
                       if row['function'] == 'root')
        assert closure['closure_defs'] == '3'
        run(['opt', '-passes=verify', closure['unit'], '-disable-output'], record=args.out / 'commands.log').stdout
        run(['clang', work / 'driver.c', closure['unit'], '-o', work / 'closure-oracle'], record=args.out / 'commands.log').stdout
        run([work / 'closure-oracle'], record=args.out / 'commands.log').stdout
        # A whole-module input can still have definitions outside the selected
        # component. Keep the original extraction behavior for that input.
        (work/'subset.c').write_text('long chosen(long x){return x+1;} '
                                   'long unrelated(long x){return x+9;}')
        run(['clang', '-O1', '-g', '-emit-llvm', '-c', work / 'subset.c', '-o', work / 'subset.bc'], record=args.out / 'commands.log').stdout
        (work/'subset.members').write_text('chosen\n')
        run([args.linker.resolve(), '--input', work / 'subset.bc', '--members', work / 'subset.members', '--entry', 'chosen', '--out', work / 'selected.bc', '--graph', work / 'selected.tsv'], record=args.out / 'commands.log').stdout
        selected = run(['llvm-dis', work / 'selected.bc', '-o', '-'], record=args.out / 'commands.log').stdout
        assert not any(line.startswith('define ') and '@unrelated(' in line
                       for line in selected.splitlines())
        (work/'subset-driver.c').write_text('extern long chosen(long); '
                                          'int main(void){return chosen(17)!=18;}')
        run(['clang', work / 'subset-driver.c', work / 'selected.bc', '-o', work / 'subset-execute'], record=args.out / 'commands.log').stdout
        run([work / 'subset-execute'], record=args.out / 'commands.log').stdout
        from runtime.tests.test_section_metadata_kvm import prepare_opaque_source_units
        opaque = work/'opaque';opaque.mkdir()
        _, manifest = prepare_opaque_source_units(opaque)
        products = json.loads(manifest.read_text())
        table = opaque/'units.tsv'
        table.write_text('function\tunit\n'+''.join(
            row['function']+'\t'+str(manifest.parent/row['id']/'lowered.bc')+'\n'
            for row in products))
        (opaque/'members').write_text(''.join(row['function']+'\n' for row in products))
        invocation = [args.linker.resolve(), '--units', table, '--compiled-units',
                      '--members', opaque/'members', '--entry', 'root',
                      '--out', opaque/'linked.bc', '--graph', opaque/'calls.tsv']
        assert 'compiled_argument_extensions helper attributes=1' in run([*invocation], record=args.out / 'commands.log').stdout
        (opaque/'driver.c').write_text(DRIVER.replace('6*x+15','13*x+7') +
            '\nunsigned long _copy_from_user(void *to,const void *from,unsigned long n){return 0;}\n'
            '_Bool is_vmalloc_addr(const void *p){return 0;}\n')
        run(['clang', '-Wno-override-module', opaque / 'driver.c', opaque / 'linked.bc', '-o', opaque / 'execute'], record=args.out / 'commands.log').stdout
        run([opaque / 'execute'], record=args.out / 'commands.log').stdout
        run(['opt', '-passes=globaldce', opaque / 'linked.bc', '-o', opaque / 'dce.bc'], record=args.out / 'commands.log').stdout
        linked = run(['llvm-dis', opaque / 'dce.bc', '-o', '-'], record=args.out / 'commands.log').stdout
        assert any(line.startswith('define ') and '@idle_view(' in line for line in linked.splitlines())
        assert not any(line.startswith('define ') and '@stack_view(' in line for line in linked.splitlines())
        assert '!ebpfos.inlined.calls =' in linked and '!"stack_view"' in linked
        # Exercise the packaging proof with the actual erased-body IR.
        from tests.toolchain import build
        lines = linked.splitlines()
        index = next(i for i,line in enumerate(lines) if line.startswith('define ') and '@root(' in line)
        assert 'section ".text"' in lines[index]
        lines[index] = lines[index].replace('section ".text"', 'section "component/root"')
        package_ir = '\n'.join(lines)+'\n'
        (opaque/'package.ll').write_text(package_ir)
        run(['llvm-as', opaque / 'package.ll', '-o', opaque / 'package-input.bc'], record=args.out / 'commands.log').stdout
        description = opaque/'component.json'
        description.write_text(json.dumps(dict(members=[row['function'] for row in products],
                                              entry_points=['root'])))
        packager = build('component_link/native_component.cpp')
        packaging = [packager,'--ir',description,opaque/'package-input.bc',opaque/'packaged.bc']
        run([*packaging], record=args.out / 'commands.log').stdout
        # Without selected-member retention, the real load-entry DCE loses
        # a private body that is not reached from this particular root.
        (opaque/'unretained.ll').write_text('\n'.join(
            line for line in lines if not line.startswith('@llvm.compiler.used ='))+'\n')
        run(['llvm-as', opaque / 'unretained.ll', '-o', opaque / 'unretained.bc'], record=args.out / 'commands.log').stdout
        run(['opt', '-passes=globaldce', opaque / 'unretained.bc', '-o', opaque / 'package-input.bc'], record=args.out / 'commands.log').stdout
        refused_retention = subprocess.run(list(map(str,packaging)),capture_output=True,text=True)
        (args.out/'member-retention-refusal.log').write_text(refused_retention.stdout+refused_retention.stderr)
        assert refused_retention.returncode and 'missing member body: idle_view' in refused_retention.stderr
        (opaque/'package.ll').write_text('\n'.join(
            line for line in lines if not line.startswith('!ebpfos.inlined.calls ='))+'\n')
        run(['llvm-as', opaque / 'package.ll', '-o', opaque / 'package-input.bc'], record=args.out / 'commands.log').stdout
        refused_member = subprocess.run(list(map(str,packaging)),capture_output=True,text=True)
        (args.out/'inlined-member-refusal.log').write_text(refused_member.stdout+refused_member.stderr)
        assert refused_member.returncode and 'missing member body: stack_view' in refused_member.stderr
        helper = next(row for row in products if row['function']=='helper')
        product = manifest.parent/helper['id']/'lowered.bc'
        text = run(['llvm-dis', product, '-o', '-'], record=args.out / 'commands.log').stdout
        assert 'name: "opaque"' in text
        # Equal spellings do not establish one retained opaque declaration.
        (opaque/'wrong.ll').write_text(text.replace(
            '!DICompositeType(tag: DW_TAG_structure_type, name: "opaque"',
            'distinct !DICompositeType(tag: DW_TAG_structure_type, name: "opaque"'))
        run(['llvm-as', opaque / 'wrong.ll', '-o', product.resolve()], record=args.out / 'commands.log').stdout
        refused = subprocess.run(list(map(str,invocation)),capture_output=True,text=True)
        (args.out/'opaque-refusal.log').write_text(refused.stdout+refused.stderr)
        assert refused.returncode and 'component unit ABI mismatch' in refused.stderr, refused.stderr
    print('FUNCTION_UNITS_HOST_PASS alias canonicalization, one body/unit, full closure, three compiled calls, BPF codegen, opaque identity and narrow-input normalization; 201 inputs per form; KVM unmeasured')


if __name__ == '__main__':
    main()
