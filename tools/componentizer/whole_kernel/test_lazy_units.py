#!/usr/bin/env python3
"""Lazy extraction retains exact selected IR, source contracts and inventory IDs."""
import argparse
import csv
import gzip
import json
import time
import os
import re
from pathlib import Path
import subprocess
import tempfile


SOURCE = '''
typedef unsigned long word;
struct node { struct node *next; word value; };
volatile word storage[2] = {7, 11};
extern word foreign(word);
__attribute__((noinline)) word helper(word n) { return n + storage[0]; }
word recursive(word n) { return n ? recursive(n - 1) : helper(n); }
struct node *pointer_result(struct node *p) { return p->next; }
word other(word n) { return n * 3; }
word assembly_static(word n) {
  static volatile word counter;
  asm volatile("addq $3, %0" : "+r"(n) : : "cc");
  return n + counter++;
}
word percpu_read(void) {
  word result;
  asm volatile("movq %%gs:0, %0" : "=r"(result));
  return result;
}
word (*callback)(word) = other;
word root(word n, struct node *p) {
  return helper(n) + foreign(n) + callback(n) + pointer_result(p)->value;
}
'''


def qualify_source(args):
    """Compare a real parallel Source window with its retained serial inputs."""
    from tools.componentizer.whole_kernel.compile_source import compile_source
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    rows = compile_source(args.source, args.compiler, args.native, output/'compiled',
        jobs=args.jobs, extract_options=('--start', str(args.start), '--count', str(args.count)))
    comparisons = []
    for row in rows:
        parallel = output/'compiled'/row['id']/'source.bc'
        serial = args.baseline/(args.baseline_prefix+row['id'])/'source.bc'
        comparisons.append(dict(id=row['id'], function=row['function'],
                                matched=parallel.read_bytes() == serial.read_bytes()))
    metrics = json.loads(gzip.decompress((output/'compiled/cache-metrics.json.gz').read_bytes()))
    memory = json.loads((output/'compiled/compilation-metrics.json').read_text())
    operations = {name: value for name, value in metrics['operations'].items()
                  if name.startswith(('source_unit_', 'source_extraction_', 'function_result_'))}
    result = dict(source=str(args.source), baseline=str(args.baseline),
        start=args.start, count=args.count, jobs=args.jobs,
        wall_seconds=time.monotonic()-started, peak_job_rss_bytes=memory['peak_job_rss_bytes'],
        operations=operations, comparisons=comparisons)
    (output/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    with (output/'units.csv').open('w') as stream:
        writer = csv.DictWriter(stream, ['id', 'function', 'matched'], lineterminator='\n')
        writer.writeheader();writer.writerows(comparisons)
    for row in comparisons:
        if not row['matched']:
            for label, source in [('parallel', output/'compiled'/row['id']/'source.bc'),
                    ('serial', args.baseline/(args.baseline_prefix+row['id'])/'source.bc')]:
                subprocess.run(['llvm-dis-18', source, '-o', output/(label+'.ll')], check=True)
            raise AssertionError('parallel Source bytes differ: '+row['function']+'; see '+str(output))
    assert len(rows) == args.count, 'requested Source window is incomplete'
    print(json.dumps({key:value for key,value in result.items() if key != 'comparisons'}), flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--before', type=Path, help='compare an earlier extractor on identical inputs')
    parser.add_argument('--source', type=Path, help='qualify a window of a retained real Source module')
    parser.add_argument('--compiler', type=Path)
    parser.add_argument('--native', type=Path)
    parser.add_argument('--baseline', type=Path, help='retained serial compilation input directory')
    parser.add_argument('--baseline-prefix', default='0_', help='serial module ID prefix')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--jobs', type=int, default=len(os.sched_getaffinity(0)))
    parser.add_argument('--start', type=int, default=0)
    parser.add_argument('--count', type=int, default=256)
    args = parser.parse_args(argv)
    if args.source is not None:
        if any(getattr(args, name) is None for name in ('compiler', 'native', 'baseline', 'output')):
            parser.error('--source needs --compiler, --native, --baseline and --output')
        return qualify_source(args)
    tool = args.tool.resolve()
    with tempfile.TemporaryDirectory(prefix='wk-lazy-units-') as tmp:
        work = Path(tmp)
        from tools import toolchain
        from tools.aot.build import compiler_flags
        plugin = toolchain.path('function-sections.so')
        frontend = toolchain.path('aot-source-declarations.so')
        stable_units = []
        for label, value in [('before', 7), ('relocated', 7), ('changed', 8)]:
            tree, build = work/label/'kernel', work/label/'build'
            tree.mkdir(parents=True);build.mkdir()
            (build/'source-declarations.so').symlink_to(frontend)
            (tree/'stable.c').write_text('const char *location(void) { return __FILE__; }\n'
                'static long local(long n) { return n + 3; }\n'
                'long stable(long n) { return local(n) + 1; }\n'
                'extern long verifier(void); long caller(void) { return verifier(); }\n')
            (tree/'verifier.c').write_text('long verifier(void) { return '+str(value)+'; }\n')
            import shlex
            flags = shlex.split(compiler_flags(build, plugin, plugin, False,
                source=tree, work=build))
            environment = dict(os.environ, SOURCE_DATE_EPOCH='0',
                EBPFOS_NATIVE_SOURCE_TREE=str(tree), EBPFOS_NATIVE_BUILD_TREE=str(build))
            for name in ('stable', 'verifier'):
                subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c',
                    *flags, tree/(name+'.c'), '-o', build/(name+'.bc')],
                    cwd=build, env=environment, check=True)
            subprocess.run(['llvm-link-18', build/'stable.bc', build/'verifier.bc',
                '-o', build/'linked.bc'], check=True)
            subprocess.run([tool, '--input', build/'linked.bc', '--out', build/'units',
                '--select-function=stable,location,caller'], check=True, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, env=environment)
            rows = list(csv.DictReader((build/'units/functions-0.tsv').open(), delimiter='\t'))
            stable_units.append({row['function']:(build/'units'/(row['id']+'.bc')).read_bytes()
                                 for row in rows})
        assert stable_units[0] == stable_units[1] == stable_units[2], 'unchanged source unit differs across roots/kernel edits'
        (work/'source.c').write_text(SOURCE)
        (work/'aliases.c').write_text(SOURCE + '''
word alias(word) __attribute__((alias("helper")));
word alias_root(word n) { return alias(n) + helper(n); }
word (*alias_pointer)(word) = alias;
word alias_address_root(word n) { return alias_pointer(n); }
struct node *pointer_alias(struct node *) __attribute__((alias("pointer_result")));
word pointer_alias_root(struct node *p) { return pointer_alias(p)->value; }
extern volatile word data_alias[2] __attribute__((alias("storage")));
word data_root(word n) { return data_alias[n & 1]; }
''')
        (work/'data.c').write_text(SOURCE + '''
extern volatile word data_alias[2] __attribute__((alias("storage")));
word data_root(word n) { return data_alias[n & 1]; }
''')
        for source in ('source', 'aliases', 'data'):
            subprocess.run(['clang-18', '-O0', '-g', '-emit-llvm', '-c',
                            work/(source+'.c'), '-o', work/(source+'.bc')], check=True)
            subprocess.run(['llvm-dis-18', work/(source+'.bc'),
                            '-o', work/(source+'.ll')], check=True)
        cases = [('selected', 'source.bc', ['--select-function=helper,root']),
                 ('shard', 'source.bc', ['--shard=1', '--shards=2', '--start=1', '--count=4']),
                 ('inventory', 'source.bc', ['--inventory']),
                 ('prepare', 'source.bc', ['--prepare']),
                 ('native pointer ABI', 'source.bc', ['--native-pointer-results', '--select-function=helper,root']),
                 ('closure', 'source.bc', ['--select-function=root,recursive', '--direct-call-closure']),
                 ('aliases', 'aliases.bc', ['--select-function=alias_root,data_root,alias_address_root,pointer_alias_root']),
                 ('alias closure', 'aliases.bc', ['--select-function=alias_root,pointer_alias_root', '--direct-call-closure']),
                 ('alias text', 'aliases.ll', ['--select-function=alias_root,alias_address_root']),
                 ('data aliases', 'data.bc', ['--select-function=helper,data_root']),
                 ('asm statics percpu', 'source.bc', ['--select-function=assembly_static,percpu_read']),
                 ('text', 'source.ll', ['--select-function=helper,root'])]
        for label, source, selection in cases:
            outputs = []
            for lazy in (False, True, None):
                dest = work/(label+'-'+str(lazy))
                argv = [tool, '--input', work/source, '--out', dest, *selection]
                if lazy is not None:
                    argv.append('--lazy-input='+str(lazy).lower())
                measured = subprocess.run(argv, capture_output=True)
                assert measured.returncode == 0, (label, measured.stderr.decode())
                files = {p.name: p.read_bytes() for p in dest.iterdir()}
                if args.before:
                    old_dest = work/(label+'-before-'+str(lazy))
                    old_argv = [args.before.resolve(), '--input', work/source, '--out', old_dest, *selection]
                    if lazy is not None:
                        old_argv.append('--lazy-input='+str(lazy).lower())
                    previous = subprocess.run(old_argv, capture_output=True, check=True)
                    assert measured.stdout == previous.stdout, (label, 'stdout changed')
                    assert files == {p.name:p.read_bytes() for p in old_dest.iterdir()}, (label, 'output changed')
                outputs.append((measured.stdout, files))
                for p in dest.glob('*.bc'):
                    subprocess.run(['opt-18', '-passes=verify', p, '-disable-output'], check=True)
                    if label == 'native pointer ABI':
                        ir = subprocess.check_output(['llvm-dis-18', p, '-o', '-'], text=True)
                        assert 'ebpfos.native.pointer-results' in ir
            assert outputs[0] == outputs[1] == outputs[2], label
            assert outputs[0][1], label
            print(label, 'PASS')
        # Extraction after preparation must retain contracts on actual callees
        # when they become declarations, including body-derived result types.
        source = work/'prepare-True/linked.bc'
        outputs = []
        for lazy in (False, True):
            dest = work/('prepared-'+str(lazy))
            subprocess.run([tool, '--input', source, '--out', dest,
                            '--select-function=helper,root', '--lazy-input='+str(lazy).lower()], check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            outputs.append({p.name: p.read_bytes() for p in dest.iterdir()})
        assert outputs[0] == outputs[1], 'prepared contracts'
        ir = subprocess.check_output(['llvm-dis-18', work/'selected-True/6.bc', '-o', '-'], text=True)
        assert 'declare' in ir and '@helper(' in ir and '@pointer_result(' in ir
        assert '@storage' in subprocess.check_output(
            ['llvm-dis-18', work/'selected-True/0.bc', '-o', '-'], text=True)
        with (work/'selected-True/functions-0.tsv').open() as stream:
            root = next(row for row in csv.DictReader(stream, delimiter='\t') if row['function']=='root')
        assert set(root['callees'].split(',')) == {'helper', 'foreign', 'pointer_result', 'other'}
        # The initializer needs the compiled function value. It does not
        # establish a closed target set for the mutable callback load.
        assert root['indirect'] == '1'
        print('prepared contracts', 'PASS')

        # An unrelated body must stay lazy even when the module has a callable
        # alias. Use the existing peak-RSS diagnostic on one synthetic input;
        # this is not a configured-image extraction or coverage measurement.
        large = work/'alias-memory.ll'
        lines = ['@alias = alias i64 (i64), ptr @helper',
                 'define i64 @helper(i64 %n) { ret i64 %n }',
                 'define i64 @root(i64 %n) { %a = call i64 @alias(i64 %n)',
                 '%b = call i64 @helper(i64 %a)', 'ret i64 %b }',
                 'define i64 @unrelated(i64 %n) {']
        previous = '%n'
        for index in range(60000):
            name = '%v'+str(index)
            lines.append(name+' = add i64 '+previous+', 1')
            previous = name
        lines.extend(['ret i64 '+previous, '}'])
        large.write_text('\n'.join(lines)+'\n')
        bitcode = work/'alias-memory.bc'
        subprocess.run(['llvm-as-18', large, '-o', bitcode], check=True)
        products, peaks = [], []
        for lazy in (False, True):
            dest = work/('alias-memory-'+str(lazy))
            result = subprocess.run([tool, '--input', bitcode, '--out', dest,
                '--select-function=root', '--lazy-input='+str(lazy).lower()],
                capture_output=True, text=True, check=True)
            products.append({p.name:p.read_bytes() for p in dest.iterdir()})
            peaks.append(int(re.search(r'WK_EXTRACT_PEAK_KIB (\d+)', result.stderr)[1]))
        assert products[0] == products[1], 'alias memory output changed'
        assert peaks[1] < peaks[0], peaks
        print('alias_memory eager_kib='+str(peaks[0])+' lazy_kib='+str(peaks[1]), flush=True)

        # Global debug graphs are reached by the value materializer too, even
        # when no function signature names their type. Keep all unit bytes
        # stable while sharing those immutable graphs across extraction.
        records = work/'global-types.c'
        records.write_text('typedef unsigned long word;\nstruct record {\n'+
            ''.join('word field_'+str(i)+';\n' for i in range(2048))+
            '};\nvolatile struct record source_record;\n'+
            ''.join('word reader_'+str(i)+'(void){return source_record.field_0 + '+str(i)+';}\n'
                    for i in range(192)))
        bitcode = work/'global-types.bc'
        subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', records,
                        '-o', bitcode], check=True)
        products, peaks = [], []
        producers = [args.before.resolve(), tool] if args.before else [tool]
        for index, producer in enumerate(producers):
            dest = work/('global-types-'+str(index))
            measured = subprocess.run([producer, '--input', bitcode, '--out', dest],
                                     capture_output=True, text=True, check=True)
            products.append({p.name:p.read_bytes() for p in dest.iterdir()})
            peaks.append(int(re.search(r'WK_EXTRACT_PEAK_KIB (\d+)', measured.stderr)[1]))
            for unit in dest.glob('*.bc'):
                subprocess.run(['opt-18', '-passes=verify', unit, '-disable-output'], check=True)
        if args.before:
            assert products[0] == products[1], 'global type contracts or unit bytes changed'
            assert peaks[1] < peaks[0], peaks
        print('global_types peak_kib='+str(peaks), flush=True)

        # Native LTO can promote a private pointer input to a scalar without
        # changing its arity. Exporting that root must describe the physical
        # value before its source-private flag is cleared.
        promoted = work/'promoted.c'
        promoted.write_text('struct bits { unsigned value; };\n'
            'static __attribute__((noinline)) unsigned promoted_scalar(const struct bits *p, unsigned salt) { return (p->value >> 3) ^ salt; }\n'
            'unsigned promoted_caller(const struct bits *p, unsigned salt) { return promoted_scalar(p, salt); }\n')
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', promoted,
                        '-o', work/'promoted-source.bc'], check=True)
        subprocess.run(['opt-18', '-passes=cgscc(argpromotion),verify',
                        work/'promoted-source.bc', '-o', work/'promoted.bc'], check=True)
        projected = []
        for lazy in (False, True):
            dest = work/('promoted-'+str(lazy))
            subprocess.run([tool, '--input', work/'promoted.bc', '--out', dest,
                '--select-function=promoted_scalar', '--lazy-input='+str(lazy).lower()],
                check=True, capture_output=True)
            unit, = dest.glob('*.bc')
            ir = subprocess.check_output(['llvm-dis-18', unit, '-o', '-'], text=True)
            assert re.search(r'define.*@promoted_scalar\(i32', ir), ir
            assert 'DIBasicType(name: "__ebpfos_bits32"' in ir, ir
            assert 'ebpfos.source.value-abi' in ir
            assert 'arg:trusted' not in ir and 'arg:nonnull' not in ir
            subprocess.run(['opt-18', '-passes=verify', unit, '-disable-output'], check=True)
            subprocess.run(['llvm-diff-18', work/'promoted.bc', unit,
                            'promoted_scalar'], check=True)
            projected.append(unit.read_bytes())
        assert projected[0] == projected[1], 'promoted root depends on lazy input'
        print('promoted_scalar ABI PASS', flush=True)

        # Direct variadic bodies survive extraction for the existing SysV
        # specializer. Ordinary outside callees remain declarations.
        variadic = work/'variadic.c'
        variadic.write_text("""#include <stdarg.h>
extern unsigned long outside(unsigned long);
__attribute__((noinline)) unsigned long gather(unsigned n, ...) {
 va_list ap; va_start(ap,n); unsigned long v=va_arg(ap,unsigned long);
 va_end(ap); return v+n;
}
__attribute__((weak,noinline)) unsigned long weak_gather(unsigned n,...) {return n;}
unsigned long variadic_root(unsigned long x) {return gather(1,x)+outside(x)+weak_gather(1,x);}
""")
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',variadic,
                        '-o',work/'variadic.bc'],check=True)
        products=[]
        for lazy in (False,True):
            dest=work/('variadic-'+str(lazy))
            subprocess.run([tool,'--input',work/'variadic.bc','--out',dest,
                '--select-function=variadic_root','--lazy-input='+str(lazy).lower()],
                capture_output=True,check=True)
            unit,=dest.glob('*.bc')
            ir=subprocess.check_output(['llvm-dis-18',unit,'-o','-'],text=True)
            assert re.search(r'define available_externally.*@gather',ir),ir
            assert re.search(r'declare.*@outside',ir),ir
            assert re.search(r'declare.*@weak_gather',ir),ir
            subprocess.run(['opt-18','-passes=verify',unit,'-disable-output'],check=True)
            products.append(unit.read_bytes())
        assert products[0]==products[1],'variadic closure depends on lazy input'
        print('variadic source closure PASS',flush=True)

        # Patch-section names have no LLVM operand edge to their source or
        # already checked boot capture. Extraction must retain both facts.
        patch=work/'runtime-patch.ll'
        patch.write_text(r'''target triple = "x86_64-pc-linux-gnu"
@patch_value = global i64 9
@__ebpfos_captured_runtime_ptr_patch_value = global i64 0, !ebpfos.runtime.capture !0, !ebpfos.runtime.native !1
@unrelated = global i64 7
define i64 @patch_root() {
 %v = call i64 asm "mov $1,$0\0A1:\0A.pushsection runtime_ptr_patch_value,\22a\22\0A.long 1b - ${2:c} - .\0A.popsection", "=r,i,i,~{dirflag},~{fpsr},~{flags}"(i64 81985529216486895,i64 8)
 ret i64 %v
}
!0 = !{!"runtime_ptr_patch_value",!"bound"}
!1 = !{}
''')
        products=[]
        for lazy in (False,True):
            dest=work/('runtime-patch-'+str(lazy))
            subprocess.run([tool,'--input',patch,'--out',dest,
                '--select-function=patch_root','--lazy-input='+str(lazy).lower()],
                capture_output=True,check=True)
            unit,=dest.glob('*.bc')
            ir=subprocess.check_output(['llvm-dis-18',unit,'-o','-'],text=True)
            assert re.search(r'^@patch_value = ',ir,re.M),ir
            assert re.search(r'^@__ebpfos_captured_runtime_ptr_patch_value = ',ir,re.M),ir
            assert '!ebpfos.runtime.capture' in ir and '!ebpfos.runtime.native' in ir
            assert '!"runtime_ptr_patch_value", !"bound"' in ir
            assert '@unrelated' not in ir
            subprocess.run(['opt-18','-passes=verify',unit,'-disable-output'],check=True)
            products.append(unit.read_bytes())
        assert products[0]==products[1],'runtime patch dependencies depend on lazy input'
        print('runtime patch source and boot capture PASS',flush=True)


if __name__ == "__main__":
    main()
