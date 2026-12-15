"""Export sectioned source bodies with the real kernel JIT, link and execute."""
from tools import toolchain
import gzip
import json
from pathlib import Path
import re
import subprocess

import pytest

from runtime.link.image import prepare
from tools.aot.elf import ELF, RELA
from tools.aot.export import collect
from tools.aot.frames import frames
from tools.aot.link import link
from tools.aot.place_sections import place
from tools.aot.prepare import prepare as prepare_export
from tools.aot.sections import load_sections, read_entry_program
from tools.kvm_guest import case_option, guest


FAMILIES = ('.init.text', '.exit.text', '.ref.text', '.noinstr.text', '.custom.text')


def prepare_fixture(folder):
    source = folder/'source.c'
    source.write_text('\n'.join(
        f'__attribute__((section("{family}"), noinline)) long body_{index}(long x) {{return x+{index+1};}}'
        for index, family in enumerate(FAMILIES)))
    native, bitcode = folder/'native.o', folder/'source.bc'
    subprocess.run(['clang-18', '-O2', '-g', '-ffunction-sections', '-c', source, '-o', native], check=True)
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    source, '-o', bitcode], check=True)
    units = folder/'units'
    units.mkdir()
    subprocess.run([toolchain.path('test-whole_kernel-split'), '--input='+str(bitcode), '--out='+str(units)], check=True)
    entries = []
    for path in sorted(units.glob('*.bc')):
        text = subprocess.check_output(['llvm-dis-18', path, '-o', '-'], text=True)
        name = next(f'body_{i}' for i in range(len(FAMILIES)) if f'define dso_local i64 @body_{i}(' in text)
        load, obj = path.with_suffix('.load.bc'), path.with_suffix('.o')
        subprocess.run([toolchain.path('test-aot-census_unit'), path, name, load], check=True)
        subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section',
                        '-filetype=obj', load, '-o', obj], check=True)
        entries.append(dict(object=str(obj), program='__wk_load_test', target=name, tier='auto'))
    return native, entries


def prepare_source_constant_pool(folder, *, control=False, compiler=None, codegen=None):
    import json
    from tools.aot.census import prepare as package
    from tools.aot.prepare_image_inputs import prepare as bind
    source = folder/'constant.c'
    source.write_text('static const unsigned char values[]={5,17,31,63};\n'
        '__attribute__((noinline)) unsigned long root(unsigned long n) {'
        'return values[n&3]^(n*13); }\n'+
        ('unsigned long control(unsigned long n){return n+1;}\n' if control else ''))
    native = folder/'native.o'
    subprocess.run(['clang-18', '-O2', '-g', '-ffunction-sections', '-c', source,
                    '-o', native], check=True)
    census = folder/'census'
    unit = census/'7'
    unit.mkdir(parents=True)
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                    source, '-o', unit/'lowered.bc'], check=True)
    # Keep actual original data definitions separate from lowered imports.
    # The shared provider index deliberately offers a different definition;
    # the existing root-local source authority must still win.
    (unit/'source.bc').hardlink_to(unit/'lowered.bc')
    ir = subprocess.check_output(['llvm-dis-18', unit/'lowered.bc', '-o', '-'], text=True)
    declaration = '@values = external constant [4 x i8], section ".ksyms"'
    import re
    ir, replaced = re.subn(r'^@values =[^\n]*', declaration, ir, count=1, flags=re.M)
    assert replaced == 1
    lowered = unit/'lowered.ll'; lowered.write_text(ir)
    subprocess.run(['llvm-as-18', lowered, '-o', unit/'imported.bc'], check=True)
    (unit/'imported.bc').replace(unit/'lowered.bc')
    other_source = folder/'other-values.c'
    other_source.write_text('static const unsigned char values[]={99,101,103,107};\n'
        'unsigned long other_values(unsigned long n){return values[n&3];}\n')
    other_ir = folder/'other-values.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                    other_source, '-o', other_ir], check=True)
    providers = folder/'providers.json'
    providers.write_text(json.dumps({'values': str(other_ir)}))
    provider_bytes = providers.read_bytes()
    rows = [dict(id='7', function='root', stage='compiled')]
    if control:
        other = census/'6'
        other.mkdir()
        (other/'lowered.bc').hardlink_to(unit/'lowered.bc')
        (other/'source.bc').hardlink_to(unit/'source.bc')
        rows.insert(0, dict(id='6', function='control', stage='compiled'))
    (census/'compilation.json').write_text(json.dumps(rows))
    reference = folder/'constant-reference'
    compiler = compiler or toolchain.path('test-aot-census_unit')
    if not codegen:
        pytest.skip('provide --pool-codegen for the shared LLVM BPF backend')
    package(census, native, reference, compiler, codegen, jobs=1,
            providers=providers)
    prepared = folder/'constant-inputs'
    package(census, native, prepared, compiler, codegen, jobs=1)
    # Resume the completed preparation before loading its actual objects.
    package(census, native, prepared, compiler, codegen, jobs=1,
            reuse_prepared=prepared)
    for row in rows:
        for name in ['load.bc', 'program.o']:
            assert (prepared/row['id']/name).read_bytes() == (reference/row['id']/name).read_bytes()
    assert providers.read_bytes() == provider_bytes
    assert not list(prepared.glob('*/providers.json'))
    names = Path(codegen).resolve().parent/'constant-names'
    bind(prepared, names, {}, jobs=1, codegen=codegen)
    entries = json.loads((prepared/'entries.json').read_text())
    objects = [Path(entry['object']) for entry in entries]
    expected = {path: path.read_bytes() for path in objects}
    assert all(not (path.parent/'compiled.o').exists() for path in objects)
    # An interruption after real backend/pool emission must preserve the last
    # complete object. Retrying uses retained LLVM, never old BPF target IDs.
    from tools.aot import prepare_image_inputs
    original_pool = prepare_image_inputs.pool
    def interrupted_pool(*args, **kwargs):
        original_pool(*args, **kwargs)
        raise InterruptedError('pool emission completed before publication')
    for path in objects:
        (path.parent/'load.bc').touch()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(prepare_image_inputs, 'pool', interrupted_pool)
        with pytest.raises(InterruptedError):
            bind(prepared, names, {}, jobs=1, codegen=codegen)
    assert all(path.read_bytes() == data for path, data in expected.items())
    bind(prepared, names, {}, jobs=1, codegen=codegen)
    assert all(path.read_bytes() == data for path, data in expected.items())
    assert all(not (path.parent/'compiled.o').exists() for path in objects)
    # Downstream plans use the retained compiler inputs without rebuilding.
    retained = [path for parent, name in ((census, 'source.bc'), (prepared, 'load.bc'))
                for path in parent.glob('*/'+name)]
    assert all(path.is_file() for path in retained)
    assert (unit/'lowered.bc').exists()
    from runtime.link.image import prepare as prepare_image
    from tools.aot.frames import frames
    from tools.aot.prepare import prepare as prepare_export
    prepare_image(entries, prepared, frame_reader=frames)
    prepare_export(prepared, prepared/'export')
    return native, prepared


def prepare_source_constant_import(tmp_path):
    source, provider = tmp_path/'root.ll', tmp_path/'constants.ll'
    source.write_text('''target triple = "bpf"
@literal = external constant [4 x i8], section ".ksyms"
@another = external constant i64, section ".ksyms"
@shared = external constant i64, section ".ksyms"
define i64 @root(i64 %x) {
 %v = load i8, ptr getelementptr ([4 x i8], ptr @literal, i64 0, i64 2)
 %n = zext i8 %v to i64
 %a = load i64, ptr @another
 %s = load i64, ptr @shared
 %p = add i64 %x, %n
 %q = add i64 %p, %a
 %r = add i64 %q, %s
 ret i64 %r
}
!llvm.module.flags = !{!0}
!0 = !{i32 2, !"Debug Info Version", i32 3}
''')
    provider.write_text('''target triple = "x86_64-pc-linux-gnu"
module asm "ret"
@literal = internal unnamed_addr constant [4 x i8] c"abcd"
@another = private unnamed_addr constant i64 0
@shared = internal constant i64 91
!llvm.module.flags = !{!0}
!0 = !{i32 1, !"Code Model", i32 2}
''')
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'literal':str(provider), 'shared':str(provider)}))
    native = tmp_path/'native.txt'; native.write_text('')
    output = tmp_path/'resolved.bc'
    subprocess.run([toolchain.path('test-aot-source_imports'), source, output, providers, native], check=True)
    return source, provider, providers, native, output


def prepare_opaque_source_units(tmp_path):
    """Typed retained packets normalize i1 without interpreting opaque data."""
    source = tmp_path/'opaque.c'
    source.write_text('struct opaque;\n'
        'extern unsigned long _copy_from_user(void *,const void *,unsigned long);\n'
        'extern _Bool is_vmalloc_addr(const void *);\n'
        '__attribute__((noinline)) long helper(long x,struct opaque *p,_Bool b)'
        '{return x*13+(p?1:0)+(b?0:1);}\n'
        'static __attribute__((noinline)) long *stack_view(long * volatile *p){return *p;}\n'
        '__attribute__((noinline)) long *idle_view(void *p){return (long *)p+1;}\n'
        'long root(long x){long value=x;long *slot=&value;return helper(*stack_view(&slot),0,1)+7+_copy_from_user(0,0,0)+is_vmalloc_addr(0);}\n')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18','-O1','-g','-ffunction-sections','-c',source,'-o',native],check=True)
    debug = """
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!1}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !2, producer: "retained packet", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !{i32 2, !"Debug Info Version", i32 3}
!2 = !DIFile(filename: "opaque.c", directory: "/source")
!3 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!4 = !DICompositeType(tag: DW_TAG_structure_type, name: "opaque", file: !2, line: 1, flags: DIFlagFwdDecl)
!5 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !4, size: 64)
!6 = !DIBasicType(name: "_Bool", size: 8, encoding: DW_ATE_boolean)
!7 = !DISubroutineType(types: !8)
!8 = !{!3, !3, !5, !6}
!9 = !DISubroutineType(types: !13)
!13 = !{!3, !3}
!20 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !3, size: 64)
!21 = !DISubroutineType(types: !22)
!22 = !{!20, !25}
!25 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !20, size: 64)
!26 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!27 = !DISubroutineType(types: !28)
!28 = !{!20, !26}
!11 = distinct !DISubprogram(name: "root", scope: !2, file: !2, line: 2, type: !9, scopeLine: 2, spFlags: DISPFlagDefinition, unit: !0)
!12 = !DILocation(line: 2, column: 1, scope: !11)
"""
    caller = """declare !dbg !10 fastcc i64 @helper(i64, ptr, i1 zeroext)
declare !dbg !23 ptr @stack_view(ptr)
declare i64 @_copy_from_user(ptr, ptr, i64)
declare zeroext i1 @is_vmalloc_addr(ptr)
define i64 @root(i64 %x) !dbg !11 {
 %slot = alloca i64
 store i64 %x, ptr %slot
 %holder = alloca ptr
 store ptr %slot, ptr %holder
 %view = call ptr @stack_view(ptr %holder), !dbg !12
 %value = load i64, ptr %view
 %v = call fastcc i64 @helper(i64 %value, ptr null, i1 zeroext true), !dbg !12
 %r = add i64 %v, 7
 %copy = call i64 @_copy_from_user(ptr null, ptr null, i64 0), !dbg !12
 %first = add i64 %r, %copy
 %flag = call zeroext i1 @is_vmalloc_addr(ptr null), !dbg !12
 %wide = zext i1 %flag to i64
 %sum = add i64 %first, %wide
 ret i64 %sum
}
!10 = !DISubprogram(name: "helper", scope: !2, file: !2, line: 1, type: !7, spFlags: 0)
!23 = !DISubprogram(name: "stack_view", scope: !2, file: !2, line: 3, type: !21, spFlags: 0)
"""
    provider = """define fastcc i64 @helper(i64 %x, ptr %p, i1 %b) !dbg !10 {
 %inline = call i64 @inline_add(i64 %x), !dbg !31
 %input = sub i64 %inline, 7
 %v = call i64 @outlined_scalar(i64 %input), !dbg !31
 %nonnull = icmp ne ptr %p, null
 %a = zext i1 %nonnull to i64
 %not = xor i1 %b, true
 %c = zext i1 %not to i64
 %sum = add i64 %v, %a
 %r = add i64 %sum, %c
 ret i64 %r
}
declare i64 @inline_add(i64) alwaysinline
declare i64 @outlined_scalar(i64)
!31 = !DILocation(line: 1, column: 1, scope: !10)
!10 = distinct !DISubprogram(name: "helper", scope: !2, file: !2, line: 1, type: !7, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
"""
    pointer = """define ptr @stack_view(ptr %p) !dbg !23 {
 %result = load volatile ptr, ptr %p
 ret ptr %result, !dbg !24
}
!23 = distinct !DISubprogram(name: "stack_view", scope: !2, file: !2, line: 3, type: !21, scopeLine: 3, spFlags: DISPFlagDefinition, unit: !0)
!24 = !DILocation(line: 3, column: 1, scope: !23)
"""
    idle = """define ptr @idle_view(ptr %p) !dbg !29 {
 %end = getelementptr i64, ptr %p, i64 1
 ret ptr %end, !dbg !30
}
!29 = distinct !DISubprogram(name: "idle_view", scope: !2, file: !2, line: 4, type: !27, scopeLine: 4, spFlags: DISPFlagDefinition, unit: !0)
!30 = !DILocation(line: 4, column: 1, scope: !29)
"""
    compiled = tmp_path/'compiled';compiled.mkdir()
    for name,body in [('root',caller),('helper',provider),('stack_view',pointer),('idle_view',idle)]:
        folder=compiled/name;folder.mkdir()
        ir=folder/'input.ll';ir.write_text('target triple = "bpf"\n'
            'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'+body+
            debug.replace('!llvm.module.flags = !{!1}', '!llvm.module.flags = !{!1, !32}')+
            '!32 = !{i32 1, !"Code Model", i32 '+('1' if name=='root' else '2')+'}\n')
        subprocess.run(['llvm-as-18',ir,'-o',folder/'lowered.bc'],check=True)
    # A real second compile unit is inlined into the private member before
    # component packaging, as happens in the retained kernel products.
    inline = tmp_path/'inline.c'
    inline.write_text('__attribute__((always_inline)) long inline_add(long x){return x+7;} '
                      '__attribute__((noinline)) long outlined_scalar(long x){return x*13;}')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c', inline,
                    '-o', inline.with_suffix('.bc')], check=True)
    helper = compiled/'helper/lowered.bc'
    joined = compiled/'helper/joined.bc'
    subprocess.run(['llvm-link-18', helper, inline.with_suffix('.bc'), '-o', joined], check=True)
    subprocess.run(['opt-18', '-passes=always-inline', joined, '-o', helper], check=True)
    manifest=compiled/'compilation.json'
    manifest.write_text(json.dumps([dict(id=name,function=name,stage='compiled')
                                   for name in ('root','helper','stack_view','idle_view')]))
    return native, manifest


def read(folder, name):
    return gzip.decompress((folder/'run'/(name+'.gz')).read_bytes())


def prepare_inputs(tmp_path, entries, *, component_catalog=None):
    prepared = tmp_path/'prepared'
    entries = [{**entry, 'program': read_entry_program(entry['object'])} for entry in entries]
    prepare(entries, prepared, frame_reader=frames, component_catalog=component_catalog)
    (prepared/'entries.json').write_text(json.dumps(entries)+'\n')
    prepare_export(prepared, prepared/'export')
    return {name: Path(path) for name, path in json.loads((prepared/'export/files.json').read_text()).items()}




def export_fixture(tmp_path, output, kernel, supplied, native, entries, *, constant_pools=None,
                   pool_source_files=None, component_catalog=None):
    files = prepare_inputs(tmp_path, entries, component_catalog=component_catalog)
    sections = load_sections(files)
    derived_sections = load_sections(files, '.BPF.derived_sections')
    files['image_export'] = Path(supplied)
    guest(tmp_path/'export-guest', output/'export', kernel, files,
          '/image_export /image.tsv /output/objects > /output/export.stdout 2> /output/export.stderr\n'
          'echo $? > /output/export.rc\n', 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)
    assert read(output/'export', 'export.rc').strip() == b'0', read(output/'export', 'export.stderr').decode()
    from tools.aot.prepare import pool_labels
    return collect(output/'export', tmp_path/'objects', native, None, None,
                   constant_pools=pool_labels(files, constant_pools or {},
                                              source_files=pool_source_files), sections=sections,
                   derived_sections=derived_sections)


def execute_pair(tmp_path, output, kernel, native, linked, source, *, linker_script=None, pie=False):
    check = tmp_path/'check.c'
    check.write_text(source)
    if pie:
        # Kernel address tables relocate before protection. Give only fixture
        # data with absolute address relocations the write permission a user
        # PIE's startup relocator needs; executable sections stay unchanged.
        image = ELF(linked)
        for section in image.sections:
            if section.header[1] != 4:
                continue
            target = image.sections[section.header[7]]
            if target.header[2] & 6 == 2 and any(
                    info & 0xffffffff == 1 for _, info, _ in RELA.iter_unpack(section.data)):
                target.header[2] |= 1
        image.write(linked)
    thunk = tmp_path/'return.S'
    thunk.write_text('.text\n.globl __x86_return_thunk\n__x86_return_thunk: ret\n'
                     '.section .note.GNU-stack,"",@progbits\n')
    for label, obj in [('native', native), ('jit', linked)]:
        flags = ['-Wl,-T,'+str(linker_script)] if linker_script else []
        subprocess.run(['clang-18', '-static-pie' if pie else '-static', *flags, check, obj, thunk, '-o', tmp_path/label], check=True)
        assert not pie or int.from_bytes((tmp_path/label).read_bytes()[16:18], 'little') == 3
    guest(tmp_path/'execution-guest', output/'execution', kernel,
          {label: tmp_path/label for label in ('native', 'jit')},
          '/native > /output/native.stdout\necho $? > /output/native.rc\n'
          '/jit > /output/jit.stdout\necho $? > /output/jit.rc\n', 'run',
          memory_mib=2048, timeout_seconds=180, retire_staging=True)
    for label in ('native', 'jit'):
        assert read(output/'execution', label+'.rc').strip() == b'0'
    assert read(output/'execution', 'native.stdout') == read(output/'execution', 'jit.stdout')


@pytest.mark.guest
def test_header_layout_refresh_keeps_current_native_fields(request, tmp_path, monkeypatch):
    codegen = case_option(request, '--codegen')
    compiler = case_option(request, '--source-compiler')
    if not codegen or not compiler:
        pytest.skip('provide --codegen and --source-compiler')
    from tests.toolchain import ROOT, build, libbpf
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'header-layout'
    output.mkdir(parents=True, exist_ok=True)
    header, source = tmp_path/'layout.h', tmp_path/'source.c'
    source.write_text('#include "layout.h"\n'
        'extern unsigned long section_header_other(const unsigned long *);\n'
        '__attribute__((section(".init.text"),noinline)) '
        'unsigned long section_header_layout(struct header_record *p){return p->value+section_header_other(&p->first);}\n')
    flags = ['clang-18', '-O2', '-g', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387']
    versions = []
    reader = toolchain.path('test-whole_kernel-source_ownership')
    for label, declaration in [('old', 'unsigned long first,value;'),
                                ('current', 'unsigned long first; union {unsigned long added[3];}; unsigned long value;')]:
        header.write_text('struct header_record {'+declaration+'};\n')
        bitcode = tmp_path/(label+'.bc')
        subprocess.run([*flags, '-emit-llvm', '-c', source, '-o', bitcode], check=True)
        owner = json.loads(subprocess.check_output([reader, bitcode], text=True))
        layouts = [json.loads(row['layout']) for row in map(json.loads,
            subprocess.check_output([reader, '--layouts', bitcode], text=True).splitlines())]
        versions.append((owner, next(row for row in layouts if row['name'] == 'header_record')))
    assert versions[0][0]['source_checksum'] == versions[1][0]['source_checksum']
    assert versions[0][1]['members'][-1]['offset'] == 64
    assert versions[1][1]['members'][-1]['offset'] == 256
    assert Path(versions[1][1]['file']).name == 'layout.h'
    (tmp_path/'feature-bits.tsv').write_text('')  # This source fixture has no alternatives.
    native, lowered, load, obj = (tmp_path/name for name in
        ('native.o', 'lowered.bc', 'load.bc', 'program.o'))
    other=tmp_path/'other.c'
    other.write_text('#include "layout.h"\n'
        'unsigned long section_header_other(const unsigned long *p){return *p;}\n')
    subprocess.run([*flags,'-emit-llvm','-c',other,'-o',tmp_path/'other.bc'],check=True)
    subprocess.run([*flags,'-c',source,'-o',tmp_path/'main-native.o'],check=True)
    subprocess.run([*flags,'-c',other,'-o',tmp_path/'other-native.o'],check=True)
    subprocess.run(['ld','-r',tmp_path/'main-native.o',tmp_path/'other-native.o','-o',native],check=True)
    subprocess.run([case_option(request, '--pahole', default='pahole'), '-J', native], check=True)
    from tools.componentizer.whole_kernel.compile_source import compile_source
    compiled = tmp_path/'compiled'
    modules=[tmp_path/'current.bc',tmp_path/'other.bc']
    monkeypatch.setenv('EBPFOS_NATIVE_BODY_IR', str(tmp_path/'other.bc'))
    # A hard stop must leave the observed peak without running a finalizer.
    import signal
    import sys
    import time
    interrupted = tmp_path/'interrupted'
    command = [sys.executable, str(ROOT/'tools/compiler.py'), 'whole-kernel', 'compile-source',
               '--compiler', str(compiler), '--native', str(native), '--output', str(interrupted),
               '--jobs', '1', *[arg for module in modules for arg in ('--source', str(module))]]
    metrics_path = interrupted/'compilation-metrics.json'
    with subprocess.Popen(command, start_new_session=True) as process:
        try:
            while not metrics_path.exists() and process.poll() is None:
                time.sleep(.01)
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
    assert process.returncode == -signal.SIGKILL
    metrics = json.loads(metrics_path.read_text())
    assert metrics['complete'] is False
    assert metrics['peak_job_rss_bytes'] > 0
    assert not (interrupted/'compilation.json').exists()
    # Consume each real compiler result before extracting the next unit.
    from concurrent.futures import ThreadPoolExecutor
    from tools.componentizer.whole_kernel import compile_source as source_pipeline
    class StreamingPool(ThreadPoolExecutor):
        uncollected = set()
        def submit(self, *args, **kwargs):
            assert not self.uncollected
            future = super().submit(*args, **kwargs)
            self.uncollected.add(future)
            result = future.result
            def collect(*args, **kwargs):
                value = result(*args, **kwargs)
                self.uncollected.remove(future)
                return value
            future.result = collect
            return future
    monkeypatch.setattr(source_pipeline, 'ThreadPoolExecutor', StreamingPool)
    rows = compile_source(modules, compiler, native, compiled, jobs=1)
    assert all(row['stage'] == 'compiled' for row in rows)
    metrics = json.loads((compiled/'compilation-metrics.json').read_text())
    assert metrics['complete'] is True and metrics['peak_job_rss_bytes'] > 0
    assert not (compiled/'compilation-metrics.json.new').exists()
    checkpoint = [json.loads(line) for line in (compiled/'compilation.partial.jsonl').read_text().splitlines()]
    assert {row['id']: row for row in checkpoint} == {row['id']: row for row in rows}
    unit = compiled/next(row['id'] for row in rows if row['function']=='section_header_layout')
    assert b'native_readonly_calls 1' in gzip.decompress((unit/'logs/types.gz').read_bytes())
    (compiled/'compilation.json').unlink()
    rows = compile_source(modules, compiler, native, compiled,
                          jobs=1, reemit_codegen=True)
    assert all(row['stage'] == 'compiled' for row in rows)
    # Expose the same lowered source function, without a synthetic caller.
    # syscall test_run supplies a real kernel ctx allocation to this pointer ABI.
    subprocess.run([toolchain.path('test-whole_kernel-batch_driver'), '--input', unit/'lowered.bc',
                    '--entry', 'section_header_layout', '--trusted-entry', '--out', load], check=True)
    subprocess.run([codegen, '-stack-size-section', load, '-o', obj], check=True)
    prepared = tmp_path/'prepared'
    prepare([dict(object=str(obj), program='section_header_layout',
                  target='section_header_layout', tier='auto')], prepared)
    control = tmp_path/'native-result-control'
    library = libbpf()
    subprocess.run(['clang-18', '-static', '-O2', '-ffunction-sections',
                    '-fdata-sections', '-Wl,--gc-sections',
                    '-Dnative_result_case=section_header_layout',
                    '-I'+str(library.parent.parent/'uapi'),
                    '-I'+str(ROOT/'kernel/include/uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'),
                    ROOT/'runtime/aot/native_result_control.c',
                    ROOT/'runtime/link/entry_bpf.c', native, library,
                    '-lelf', '-lz', '-lzstd', '-o', control], check=True)
    files = {p.name:p for p in prepared.iterdir() if p.is_file()}
    files['native-result-control'] = control
    guest(tmp_path/'execution-guest', output/'execution', kernel, files,
          '/native-result-control /image.tsv > /output/control.stdout 2> /output/control.stderr\n'
          'echo $? > /output/control.rc\n', 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)
    assert read(output/'execution', 'control.rc').strip() == b'0', read(output/'execution', 'control.stderr').decode()
    assert read(output/'execution', 'control.stdout').splitlines()[-1] in (b'verified,1', b'trusted,1')


@pytest.mark.guest
def test_runtime_immediate_keeps_original_boot_patch_table(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    codegen = case_option(request, '--codegen')
    if not supplied or not codegen:
        pytest.skip('provide --symbol-export-driver and --codegen')
    from tests.toolchain import build
    from tools.aot.capture_sites import bind
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'runtime-immediate'
    output.mkdir(parents=True, exist_ok=True)
    source, native, original, lowered, load, obj = (tmp_path/name for name in
        ('source.c', 'native.o', 'source.bc', 'lowered.bc', 'load.bc', 'program.o'))
    source.write_text(r'''
__attribute__((section(".init.text"),noinline))
unsigned long section_runtime_word(void) {
 unsigned long word;
 asm("mov %1,%0\n1:\n.pushsection runtime_ptr_test_word,\"a\"\n"
     ".long 1b-%c2-.\n.popsection"
     : "=r"(word) : "i"(0x123456789abcdefULL), "i"(8));
 return word;
}
''')
    flags = ['clang-18', '-O2', '-g', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387']
    subprocess.run([*flags, '-c', source, '-o', native], check=True)
    subprocess.run([*flags, '-emit-llvm', '-c', source, '-o', original], check=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+str(toolchain.path('test-plan-x86_ir_pass-plugin')),
                    '-passes=p-x86-lower,default<O2>,verify', original, '-o', lowered], check=True)
    subprocess.run([toolchain.path('test-aot-census_unit'), lowered, 'section_runtime_word', load], check=True)
    subprocess.run([codegen, '-stack-size-section', load, '-o', obj], check=True)
    entries = export_fixture(tmp_path, output, kernel, supplied, native,
        [dict(object=str(obj), program='__wk_load_test', target='section_runtime_word', tier='auto')])
    assert any(row['section'] == '.init.text.section_runtime_word' for row in entries)
    prepared = tmp_path/'no-capture-cells'
    prepared.mkdir()
    (prepared/'preparation.csv').write_text('id,function,status\n')
    manifest, bound = tmp_path/'exports.json', tmp_path/'bound.json'
    manifest.write_text(json.dumps(entries))
    bind(native, prepared, manifest, tmp_path/'unused-compiler', bound)
    entries = json.loads(bound.read_text())
    assert any(row.get('runtime_captures') == ['runtime_ptr_test_word'] for row in entries)
    for row in entries:
        image = ELF(row['object'])
        # Current exports already consumed their native-sequence payload.
        assert all(not section.data for section in image.sections if section.name == '.bpf.aot.native')
        image.add_section('.bpf.aot.native', b'consumed transport', align=8)
        image.write(row['object'])
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=entries)
    assert not any(s.name == '.bpf.aot.native' for s in ELF(linked).sections)
    execute_pair(tmp_path, output, kernel, native, linked, r'''
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>
extern unsigned long section_runtime_word(void);
extern int32_t __start_runtime_ptr_test_word[], __stop_runtime_ptr_test_word[];
int main(void) {
 const uint64_t value=0x3456789abcdef012ULL;
 const uintptr_t page=(uintptr_t)sysconf(_SC_PAGESIZE);
 for(int32_t *row=__start_runtime_ptr_test_word;row<__stop_runtime_ptr_test_word;++row) {
  void *operand=(char *)row+*row;
  uintptr_t start=(uintptr_t)operand&-page;
  if(mprotect((void *)start,2*page,PROT_READ|PROT_WRITE|PROT_EXEC))return 1;
  __builtin_memcpy(operand,&value,sizeof(value));
 }
 if(section_runtime_word()!=value)return 2;
 puts("original boot patch table updates the emitted immediate");return 0;
}
''')


@pytest.mark.guest
def test_missing_native_target_reaches_verifier(request, tmp_path):
    from tests.toolchain import ROOT, libbpf
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'missing-native-target'
    output.mkdir(parents=True, exist_ok=True)
    source, obj, check = (tmp_path/name for name in ('source.c', 'source.o', 'check.c'))
    source.write_text('__attribute__((noinline)) long member(long x){return x+7;}\n'
        '__attribute__((section("component/section_build_only_target"))) '
        'int root(void *ctx){return member(3);}\n'
        'char LICENSE[] __attribute__((section("license"),used))="GPL";\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-c', source, '-o', obj], check=True)
    check.write_text(r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <bpf/libbpf.h>
int main(void) {
 static char log[1024*1024];
 LIBBPF_OPTS(bpf_object_open_opts, opts, .kernel_log_buf=log,
             .kernel_log_size=sizeof(log), .kernel_log_level=1);
 int handler=libbpf_register_prog_handler("component/",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,NULL);
 assert(handler>=0);
 struct bpf_object *object=bpf_object__open_file("/source.o",&opts);
 assert(!libbpf_get_error(object));
 struct bpf_program *program=bpf_object__find_program_by_name(object,"root");assert(program);
 assert(!bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT));
 assert(!bpf_program__set_attach_target(program,0,"section_build_only_target"));
 int rc=bpf_object__load(object);printf("verified load: %d\n%s",rc,log);
 assert(rc<0 && strstr(log,"Tracing programs must provide btf_id"));
 assert(bpf_program__type(program)==BPF_PROG_TYPE_TRACING);
 assert(bpf_program__expected_attach_type(program)==BPF_TRACE_REPLACE);
 bpf_object__close(object);return 0;
}
''')
    library = libbpf()
    subprocess.run(['cc', '-O2', '-static', '-I'+str(library.parent.parent/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'), check, library,
                    '-lelf', '-lz', '-lzstd', '-o', tmp_path/'check'], check=True)
    guest(tmp_path/'guest', output, kernel, {'check': tmp_path/'check', 'source.o': obj},
          '/check > /output/check.stdout 2> /output/check.stderr\necho $? > /output/check.rc\n',
          'run', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    assert gzip.decompress((output/'run/check.rc.gz').read_bytes()).strip() == b'0'


@pytest.mark.guest
@pytest.mark.parametrize("native_kind", ["absent", "variadic", "wide", "packed", "tail_record"])
def test_trusted_source_keeps_native_context(request, tmp_path, native_kind):
    if native_kind != 'absent' and not case_option(request, '--symbol-export-driver'):
        pytest.skip('provide --symbol-export-driver for the current source-export guest')
    from tests.toolchain import ROOT, build, libbpf
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/('trusted-source-'+native_kind)
    output.mkdir(parents=True, exist_ok=True)
    source, obj, check = (tmp_path/name for name in ('source.c', 'source.o', 'check.c'))
    target = 'section_build_only_target'
    if native_kind != "absent":
        codegen = case_option(request, '--codegen')
        if not codegen:
            pytest.skip('provide --codegen for native variadic source')
        target = ('_printk' if native_kind == 'variadic' else
                  'bpf_trace_run12' if native_kind == 'wide' else
                  'section_'+native_kind+'_frame')
        if native_kind == 'variadic':
            source.write_text('#include <stdarg.h>\n'
                '__attribute__((section(".init.text"),noinline)) int _printk(const char *fmt,...){'
                'va_list ap;va_start(ap,fmt);int value=va_arg(ap,int);va_end(ap);return value;}\n')
        elif native_kind == 'wide':
            arguments = ','.join('unsigned long a'+str(i) for i in range(1, 13))
            expression = '+'.join(str(i)+'*a'+str(i) for i in range(1, 13))
            source.write_text('__attribute__((section(".init.text"),noinline)) '
                'void bpf_trace_run12(unsigned long *out,'+arguments+'){*out='+expression+';}\n')
        else:
            prefix = 5 if native_kind == 'packed' else 7
            record = ('struct __attribute__((packed)) frame_record{unsigned long first;unsigned short second;};'
                      if native_kind == 'packed' else
                      'struct frame_record{unsigned long first,second;};')
            arguments = ','.join('unsigned long a'+str(i) for i in range(1, prefix+1))
            expression = '+'.join('a'+str(i) for i in range(1, prefix+1))
            source.write_text(record+'\n__attribute__((section(".init.text"),noinline)) '
                'unsigned long '+target+'('+arguments+',struct frame_record value){'
                'return '+expression+'+value.first+value.second;}\n')
        flags = ['clang-18', '-O2', '-g', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387']
        native, bitcode, lowered, load = (tmp_path/name for name in
            ('native.o', 'source.bc', 'lowered.bc', 'load.bc'))
        subprocess.run([*flags, '-c', source, '-o', native], check=True)
        subprocess.run([*flags, '-emit-llvm', '-c', source, '-o', bitcode], check=True)
        subprocess.run(['opt-18', '-load-pass-plugin='+str(toolchain.path('test-plan-x86_ir_pass-plugin')),
                        '-passes=p-x86-lower,default<O2>,verify', bitcode, '-o', lowered], check=True)
        subprocess.run([toolchain.path('test-aot-census_unit'), lowered, target, load], check=True)
        subprocess.run([codegen, '-stack-size-section', load, '-o', obj], check=True)
    else:
        source.write_text('__attribute__((noinline)) long member(long x){return x+7;}\n'
            '__attribute__((section("component/section_build_only_target"))) '
            'int root(void *ctx){return member(3); }\n'
            'char LICENSE[] __attribute__((section("license"),used))="GPL";\n')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                        '-c', source, '-o', obj], check=True)
    entries = [dict(object=str(obj), target=target, tier='auto')]
    files = prepare_inputs(tmp_path, entries)
    check.write_text('#define main image_link_main\n#include '+
        json.dumps(str(ROOT/'runtime/link/image_link.c'))+'\n#undef main\n'+
        '#define RECORD_ARGUMENT '+str(int(native_kind in ('packed', 'tail_record')))+'\n'+r'''
#include <assert.h>
int main(int argc,char **argv) {
 assert(argc==3 && !read_plan(argv[1]) && count==1);
 load_verified_tiers = !strcmp(argv[2], "verify");
 assert(entries[0].automatic && entries[0].tier==BPF_PROG_TIER_VERIFIED);
 assert(!load_object(objects));
 assert(!objects->nframes && !objects->frames && !entries[0].sizes);
 bool verified = load_verified_tiers && RECORD_ARGUMENT;
 if(load_verified_tiers && !verified) {
  assert(entries[0].verified_error<0 && entries[0].tier==BPF_PROG_TIER_TRUSTED);
  assert(entries[0].rejection);
 } else {
  assert(!entries[0].verified_error && !entries[0].rejection);
  assert(entries[0].tier==BPF_PROG_TIER_VERIFIED);
 }
 assert(entries[0].execution_tier==(verified ? BPF_PROG_TIER_VERIFIED : BPF_PROG_TIER_TRUSTED));
 struct bpf_program *p=bpf_object__find_program_by_name(objects->bpf,entries[0].program);
 assert(p && bpf_program__fd(p)==entries[0].fd);
 assert(bpf_program__type(p)==BPF_PROG_TYPE_TRACING);
 assert(bpf_program__expected_attach_type(p)==BPF_TRACE_REPLACE);
 struct bpf_prog_info info={};__u32 size=sizeof(info);
 assert(!bpf_prog_get_info_by_fd(entries[0].fd,&info,&size));
 assert(info.tier==entries[0].execution_tier && info.jited_prog_len);
 int link=bpf_link_create(entries[0].fd,0,BPF_TRACE_REPLACE,NULL);
 /* With no target or saved trampoline, tracing rejects the link itself. */
 assert(link==-EINVAL && errno==EINVAL);
 puts("fixed tracing attachment rejected");
 bpf_object__close(objects->bpf);return 0;
}
''')
    library = libbpf()
    subprocess.run(['cc', '-O2', '-static', '-ffunction-sections', '-fdata-sections',
                    '-Wl,--gc-sections', '-I'+str(library.parent.parent/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'), '-idirafter', ROOT/'kernel/include/uapi', check,
                    ROOT/'runtime/link/entry_bpf.c', library,
                    '-lelf', '-lz', '-lzstd', '-o', tmp_path/'check'], check=True)
    # Check direct image loads and verify-first selection in separate processes.
    modes = ('direct', 'verify')
    launch = ''.join(f'/check /image.tsv {mode} > /output/{mode}.stdout 2> /output/{mode}.stderr\n'
                     f'echo $? > /output/{mode}.rc\n' for mode in modes)
    guest(tmp_path/'guest', output, kernel, {**files, 'check': tmp_path/'check'},
          launch, 'run', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    for mode in modes:
        assert read(output, mode+'.rc').strip() == b'0', read(output, mode+'.stderr').decode()
        assert b'fixed tracing attachment rejected' in read(output, mode+'.stdout')

    if native_kind != "absent":
        exports = export_fixture(tmp_path, output, kernel,
            case_option(request, '--symbol-export-driver'), native, entries)
        assert any(row['function'] == target and row['section'] == '.init.text.'+target
                   for row in exports)
        linked = tmp_path/'linked.o'
        link(native, linked, tmp_path/'tiers.csv', replacements=exports)
        if native_kind == 'variadic':
            check_source = ('#include <stdio.h>\nextern int _printk(const char*,...);\n'
                'int main(void){if(_printk("x",17)!=17||_printk("x",-31)!=-31)return 1;'
                'puts("resident variadic export matches native");return 0;}\n')
        elif native_kind == 'wide':
            arguments = ','.join('unsigned long' for _ in range(12))
            values = ','.join(str(i) for i in range(1, 13))
            expected = sum(i*i for i in range(1, 13))
            check_source = ('#include <stdio.h>\nextern void bpf_trace_run12(unsigned long*,'+arguments+');\n'
                'int main(void){unsigned long out=0;bpf_trace_run12(&out,'+values+');'
                'if(out!='+str(expected)+')return 1;puts("wide native frame export matches native");return 0;}\n')
        else:
            arguments = ','.join('unsigned long' for _ in range(prefix))
            values = ','.join(str(i) for i in range(1, prefix+1))
            expected = sum(range(1, prefix+1))+40
            check_source = ('#include <stdio.h>\n'+record+'\nextern unsigned long '+target+'('
                +arguments+',struct frame_record);\nint main(void){struct frame_record value={17,23};'
                'if('+target+'('+values+',value)!='+str(expected)+')return 1;'
                'puts("native record frame matches compiler layout");return 0;}\n')
        execute_pair(tmp_path, output, kernel, native, linked, check_source)


@pytest.mark.guest
@pytest.mark.parametrize("export_cli", [False, True])
@pytest.mark.parametrize("native_operand", ["address", "call", "device-table"])
def test_native_function_addresses_keep_symbol_relocations(request, tmp_path, export_cli, native_operand, *, section_kernel_config=None, section_objtool=None):
    section_kernel_config = section_kernel_config or case_option(request, '--kernel-config')
    section_objtool = section_objtool or case_option(request, '--objtool')
    supplied = case_option(request, '--symbol-export-driver')
    if not supplied:
        pytest.skip('provide --symbol-export-driver to the current image_export driver')
    from tests.toolchain import build
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/('native-function-'+native_operand)
    output.mkdir(parents=True, exist_ok=True)
    source, original, load, obj, native = (tmp_path/name for name in
        ('source.c', 'source.bc', 'load.bc', 'program.o', 'native.o'))
    # printk is present in the minimal boot rung; ftrace_stub needs the
    # optional function tracer. Address relocation grants no callable ABI.
    target_symbol = (case_option(request, '--device-table-symbol')
                     if native_operand == 'device-table' else
                     '_printk' if native_operand == 'address' else '__SCT__bpf_arch_pred_flush')
    if not target_symbol:
        pytest.skip('provide --device-table-symbol for the configured device-table control')
    if native_operand != 'call':
        source.write_text('extern void callback(unsigned long,unsigned long,void*,void*) __asm__("'+target_symbol+'");\n'
            '__attribute__((section(".init.text"),noinline)) unsigned long native_address(void){'
            'return (unsigned long)&callback;}\n')
    else:
        source.write_text('extern void callback(void) __asm__("'+target_symbol+'");\n'
            '__attribute__((section(".init.text"),noinline)) unsigned long native_address(void){'
            'callback();return 17;}\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fPIC', '-emit-llvm',
                    '-c', source, '-o', original], check=True)
    text = subprocess.check_output(['llvm-dis-18', original, '-o', '-'], text=True)
    assert 'declare ' in text and '@'+target_symbol+'(' in text
    # The failing retained input lost its declaration DI during extraction.
    # Reproduce that metadata shape while retaining every source instruction.
    declaration = next(line for line in text.splitlines()
                       if line.startswith('declare ') and '@'+target_symbol+'(' in line)
    stripped = re.sub(r' !dbg ![0-9]+', '', declaration)
    assert stripped != declaration
    (tmp_path/'address-without-prototype.ll').write_text(text.replace(declaration, stripped))
    subprocess.run(['llvm-as-18', tmp_path/'address-without-prototype.ll', '-o', original], check=True)
    retained = tmp_path/'retained.bc'
    subprocess.run([toolchain.path('test-aot-census_unit'), original, 'native_address', retained], check=True)
    subprocess.run([toolchain.path('test-aot-census_unit'), retained, 'native_address', load], check=True)
    subprocess.run(['llc-18', '-mtriple=bpf', '-stack-size-section', '-filetype=obj',
                    load, '-o', obj], check=True)
    subprocess.run(['clang-18', '-O2', '-g', '-ffunction-sections', '-c', source, '-o', native], check=True)
    entries = [dict(object=str(obj), program='__wk_load_test', target='native_address', tier='auto')]
    if export_cli:
        import sys
        config, objtool = section_kernel_config, section_objtool
        if not config or not objtool:
            pytest.skip('set SECTION_KERNEL_CONFIG and SECTION_OBJTOOL for the canonical export CLI')
        files = prepare_inputs(tmp_path, entries)
        (tmp_path/'files.json').write_text(json.dumps({k: str(v) for k, v in files.items()}))
        subprocess.run([sys.executable, '-m', 'tools.aot.census_export', '--files', tmp_path/'files.json',
            '--driver', supplied, '--kernel-image', kernel, '--run', output/'export',
            '--output', tmp_path/'objects', '--native', native, '--objtool', objtool,
            '--config', config, '--source-config', config, '--memory-mib', '2048'], check=True)
        exports = json.loads((tmp_path/'objects/manifest.json').read_text())
    else:
        exports = export_fixture(tmp_path, output, kernel, supplied, native, entries)
    assert any(row['function'] == 'native_address' and
               row['section'] == '.init.text.native_address' for row in exports)
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    if native_operand != 'call':
        check_source = ('#include <stdio.h>\nextern unsigned long native_address(void);\n'
            'void '+target_symbol+'(unsigned long a,unsigned long b,void*c,void*d){}\n'
            'int main(void){if(native_address()!=(unsigned long)&'+target_symbol+')return 1;'
            'puts("native function address remains symbolic");return 0;}\n')
    else:
        check_source = ('#include <stdio.h>\nextern unsigned long native_address(void);\n'
            'static unsigned called;void __SCT__bpf_arch_pred_flush(void){called++;}\n'
            'int main(void){if(native_address()!=17||called!=1)return 1;'
            'puts("native assembly call remains symbolic");return 0;}\n')
    execute_pair(tmp_path, output, kernel, native, linked, check_source)


@pytest.mark.guest
def test_section_boundaries_relocate_after_jit_export(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    if not supplied:
        pytest.skip('provide --symbol-export-driver to the source-symbol-aware image_export driver')
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'section-boundaries'
    output.mkdir(parents=True, exist_ok=True)
    source, obj, native = (tmp_path/name for name in ('source.c', 'source.o', 'native.o'))
    # Export a real kernel linker-label comparison, then move the section to
    # an unrelated userspace address. Numeric build-guest bounds cannot pass.
    body = ('extern const void _sinittext, _einittext;\n'
            '__attribute__((noinline)) long in_init(unsigned long p){'
            'return p >= (unsigned long)&_sinittext && p < (unsigned long)&_einittext;}\n')
    source.write_text(body+
        '__attribute__((noinline)) long subject(void){return 11;}\n'
        '__attribute__((section("syscall"))) int entry(void *ctx){'
        'return in_init((unsigned long)&subject);}\n'
        'char LICENSE[] __attribute__((section("license"),used))="GPL";\n')
    # A const-void ksym keeps an address scalar while retaining symbol identity.
    source.write_text(source.read_text().replace('_sinittext, _einittext;',
        '_sinittext __attribute__((section(".ksyms"))), '
        '_einittext __attribute__((section(".ksyms")));'))
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                    '-c', source, '-o', obj], check=True)
    source.write_text(body+
        '__attribute__((section(".init.text"),noinline)) long subject(void){return 11;}\n')
    subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-c', source, '-o', native], check=True)
    exports = export_fixture(tmp_path, output, kernel, supplied, native,
        [dict(object=str(obj), program='entry', target='in_init', tier='auto')])
    imported = ELF(next(e['object'] for e in exports if e['function'] == 'in_init'))
    assert {'_sinittext', '_einittext'} <= {
        imported.symbol_name(s) for s in imported.symbols if s[3] == 0}
    from tools.aot.x86 import build_decoder
    from tests.toolchain import ROOT
    decoder = tmp_path/'decoder.so'
    build_decoder(ROOT/'kernel', ROOT/'.build/kernel-x86_64', decoder)
    placed, _ = place(exports, native, {'subject': '.init.text', 'in_init': '.text'},
                      decoder, tmp_path/'placed')
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=placed, decoder=decoder)
    script = tmp_path/'sections.lds'
    script.write_text('SECTIONS { .init.text : { _sinittext = .; '
                      '*(.init.text .init.text.*) _einittext = .; } } INSERT AFTER .text;\n')
    execute_pair(tmp_path, output, kernel, native, linked,
        '#include <stdio.h>\nextern long subject(void),in_init(unsigned long);\n'
        'int main(void){if(subject()!=11||!in_init((unsigned long)&subject)||'
        'in_init((unsigned long)&main))return 1;puts("final section boundaries match native");return 0;}\n',
        linker_script=script)


@pytest.mark.guest
def test_changed_source_initializers_jit_link_and_execution(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    if not supplied:
        pytest.skip('provide --symbol-export-driver to the current image_export driver')
    from tests.toolchain import build
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'source-initializers'
    output.mkdir(parents=True, exist_ok=True)
    source = tmp_path/'source.c'
    body = ('struct record {unsigned long left,right,owner;};\n'
            'extern unsigned long copy_bytes(void *,const void *,unsigned long) __asm__("_copy_from_user") __attribute__((section(".ksyms")));\n'
            '__attribute__((noinline)) void init_left(struct record *p){p->left=1;BODY}\n'
            '__attribute__((noinline)) void init_right(struct record *p){p->right=2;BODY}\n'
            '__attribute__((section("syscall"))) int entry(struct record *p){'
            'init_left(p);init_right(p);return (int)copy_bytes(p,p,0);}\n'
            'char LICENSE[] __attribute__((section("license"),used))="GPL";\n')
    source.write_text(body.replace('BODY', ''))
    old, current, native, obj, bpf = (tmp_path/name for name in
                                    ('old.bc', 'current.bc', 'native.o', 'source.o', 'source.bc'))
    subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', old], check=True)
    source.write_text(body.replace('BODY', 'p->owner=0;'))
    for target, flags in [(current, ['-emit-llvm']), (native, ['-ffunction-sections']),
                          (bpf, ['-target', 'bpf', '-emit-llvm'])]:
        subprocess.run(['clang-18', '-O2', '-g', *flags, '-c', source, '-o', target], check=True)
    # A real native boundary can carry metadata referring to another source
    # object. Its declaration and that object must belong to the extracted
    # module before serialization; no executable instruction is added here.
    text = subprocess.check_output(['llvm-dis-18', bpf, '-o', '-'], text=True)
    metadata_id = max(map(int, re.findall(r'^!(\d+) =', text, re.M)))+1
    declaration = next(line for line in text.splitlines()
                       if line.startswith('declare ') and '@_copy_from_user(' in line)
    text = text.replace(declaration, declaration.replace(
        'declare ', f'declare !source.boundary !{metadata_id} ', 1))
    annotated = tmp_path/'annotated.ll'
    annotated.write_text(text+'\n@source_metadata_state = external global i64\n'+
                         f'!{metadata_id} = !{{ptr @source_metadata_state}}\n')
    subprocess.run(['llvm-as-18', annotated, '-o', bpf], check=True)
    units = tmp_path/'units'
    subprocess.run([toolchain.path('test-whole_kernel-batch_units'), '--input', bpf, '--out', units,
                    '--select-function=entry', '--direct-call-closure'], check=True)
    unit, = units.glob('*.bc')
    extracted = subprocess.check_output(['llvm-dis-18', unit, '-o', '-'], text=True)
    assert '!source.boundary' in extracted and '@source_metadata_state = external global i64' in extracted
    packaged = tmp_path/'load.bc'
    subprocess.run([toolchain.path('test-aot-census_unit'), unit, 'entry', packaged], check=True)
    subprocess.run(['llc-18', '-mtriple=bpf', '-stack-size-section', '-filetype=obj',
                    packaged, '-o', obj], check=True)
    records = [json.loads(line) for line in subprocess.check_output(
        [toolchain.path('test-whole_kernel-source_ownership'), old, current], text=True).splitlines()]
    prior = {r['function']: r for r in records if r['input'] == str(old)}
    changed = {r['function'] for r in records if r['input'] == str(current) and
               r['source_checksum'] != prior[r['function']]['source_checksum']}
    assert {'init_left', 'init_right'} <= changed
    exports = export_fixture(tmp_path, output, kernel, supplied, native,
        [dict(object=str(obj), program='__wk_load_test', target='entry', tier='auto')])
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked,
        '#include <stdio.h>\nstruct record{unsigned long left,right,owner;};\n'
        'extern void init_left(struct record*),init_right(struct record*);\n'
        'extern int entry(struct record*);\nunsigned long _copy_from_user(void *to,const void *from,unsigned long n){return 7;}\n'
        'int main(void){struct record p={17,19,0xfeedface};init_left(&p);'
        'if(p.left!=1||p.owner)return 1;p.owner=0xfeedface;init_right(&p);'
        'if(p.right!=2||p.owner||entry(&p)!=7)return 1;puts("current source initializers match native");return 0;}\n')


@pytest.mark.guest
def test_section_metadata_jit_link_and_execution(request, tmp_path):
    supplied = case_option(request, '--export-driver')
    if not supplied:
        pytest.skip('provide --export-driver to the image_export driver')
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'section-metadata'
    output.mkdir(parents=True, exist_ok=True)
    native, entries = prepare_fixture(tmp_path)
    exports = export_fixture(tmp_path, output, kernel, supplied, native, entries)
    for entry in exports:
        family = FAMILIES[int(entry['function'].split('_')[1])]
        assert entry['section'] == (family if family == '.custom.text' else family+'.'+entry['function'])
        obj = ELF(entry['object'])
        assert obj.sections[next(obj.functions())[2]].name == entry['section']
        raw = ELF(Path(entry['object']).with_name('raw-'+Path(entry['object']).name))
        assert raw.sections[next(raw.functions())[2]].name == entry['section']
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked, '#include <stdio.h>\n'+
        '\n'.join(f'extern long body_{i}(long);' for i in range(len(FAMILIES)))+
        '\nint main(void){'+''.join(f'if(body_{i}(17)!={18+i})return 1;' for i in range(len(FAMILIES)))+
        'puts("section bodies match native");return 0;}\n')


    # Outlined scalar helpers must retain ordinary C owners without becoming
    # extra C definitions. Exercise those exact emitted bytes through the JIT.
    from tests.toolchain import build
    from tools.aot.sections import read_source_origins
    scalar = tmp_path/'scalar'; scalar.mkdir()
    scalar_output = output/'scalar'; scalar_output.mkdir()
    source = scalar/'source.c'
    source.write_text('static __attribute__((always_inline)) inline unsigned long source_add(unsigned long x) '
        '{x^=x>>1;x^=x<<2;x^=x>>4;x^=x<<8;x^=x>>16;return x+17;}\n'
        '__attribute__((section(".init.text"))) unsigned long scalar_boot(unsigned long x) '
        '{return source_add(x); }\n')
    native, bitcode, lowered, load, obj = (scalar/name for name in
        ('native.o','source.bc','lowered.bc','load.bc','program.o'))
    subprocess.run(['clang-18','-O2','-g','-ffunction-sections','-c',source,'-o',native],check=True)
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',source,'-o',bitcode],check=True)
    subprocess.run(['opt-18','-load-pass-plugin='+str(toolchain.path('test-idioms-constant_loop_counts-plugin')),
        '-passes=ebpfos-scalar-computations,verify',bitcode,'-o',lowered],check=True)
    subprocess.run([toolchain.path('test-aot-census_unit'),lowered,'scalar_boot',load],check=True)
    subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',load,'-o',obj],check=True)
    origins=read_source_origins(obj)
    generated=[record for record in origins.values() if record['compiler_generated']]
    assert generated and all(record['definition'] is None for record in generated)
    assert all(record['outlined_source_gaps'] is not None and
               not record['outlined_source_gaps']['unavailable'] for record in generated)
    assert any(owner['name']=='source_add' and owner['file']==str(source)
               for record in generated for owner in record['source_owners'])
    # The original native ELF owns definitions; emitted helper/inline owners
    # cannot create new ones. All programs still load with the catalog join.
    placement=scalar/'native.elf'
    subprocess.run(['clang-18','-nostdlib','-no-pie','-Wl,-e,scalar_boot',native,'-o',placement],check=True)
    catalog=json.loads(subprocess.check_output([toolchain.path('test-component_link-link_units'),lowered,placement,'--components']))
    entries=[dict(object=str(obj),program='__wk_load_test',target='scalar_boot',tier='auto',
        source_sections=['.init.text'],scope_records=dict(scalar_boot=dict(source_origins=origins)))]
    exported=export_fixture(scalar,scalar_output,kernel,supplied,native,entries,component_catalog=catalog)
    scopes=[json.loads(line.split('\t')[-1]) for line in (scalar/'prepared/functions.tsv').read_text().splitlines()]
    assert len(scopes)==1 and scopes[0]['source_copy']['candidate_only']
    assert 'missing_baseline_optimization_inputs' in scopes[0]['source_copy_coverage']['gaps']
    linked=scalar/'linked.o'
    link(native,linked,scalar/'tiers.csv',replacements=exported)
    execute_pair(scalar,scalar_output,kernel,native,linked,
        '#include <stdio.h>\nextern unsigned long scalar_boot(unsigned long);\n'
        'int main(void){for(unsigned long x=0;x<128;++x){unsigned long y=x;'
        'y^=y>>1;y^=y<<2;y^=y>>4;y^=y<<8;y^=y>>16;'
        'if(scalar_boot(x)!=y+17)return 1;}puts("scalar origins match native");return 0;}\n')


@pytest.mark.guest
def test_retained_mixed_lifetime_helper_jit_link_and_execution(request, tmp_path):
    supplied = case_option(request, '--export-driver')
    if not supplied:
        pytest.skip('provide --export-driver to the image_export driver')
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'mixed-helper'
    output.mkdir(parents=True, exist_ok=True)
    source, obj, native = (tmp_path/name for name in ('source.c', 'source.o', 'native.o'))
    # Each independently packaged load sees only one caller. Its outlined
    # helper inherits init/ref text, but their final shared body is permanent.
    from tests.toolchain import build
    compiler = case_option(request, '--source-compiler') or toolchain.path('test-aot-census_unit')
    entries = []
    for name, family, value in [('boot', '.init.text', 11), ('resident', '.ref.text', 17)]:
        ir, load, program = (tmp_path/(name+suffix) for suffix in ('.ll', '.bc', '.o'))
        ir.write_text('target triple = "bpf"\n'
            f'define i64 @{name}(ptr %ctx) section "{family}" {{\n'
            f'%v = call i64 @helper(i64 {value})\nret i64 %v\n}}\n'
            'define i64 @helper(i64 %x) { %v = add i64 %x, 7\nret i64 %v }\n')
        subprocess.run([str(compiler), ir, name, load], check=True)
        subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section',
                        '-filetype=obj', load, '-o', program], check=True)
        entries.append(dict(object=str(program), program=name, target=name, tier='auto'))
    controls = [('untouched', 'test %rdi,%rdi', 'jz', 'boot'),
                ('native_jump', '', 'jmp', 'boot'),
                ('native_loop', 'mov %rdi,%rcx', 'loop', 'boot'),
                ('native_jecxz', 'mov %rdi,%rcx', 'jecxz', 'resident')]
    assembly = '.text\n'
    for name, setup, branch, target in controls:
        assembly += (f'.globl {name}\n.type {name},@function\n{name}:\n{setup}\n'
                     f'{branch} .L{target}\nmov $31,%eax\nret\n.size {name},.-{name}\n')
    assembly += '.set .Lboot,boot\n.set .Lresident,resident\n'
    source.write_text('long boot(void){return 18;}\nlong resident(void){return 24;}\n'
                      '__asm__('+json.dumps(assembly)+');\n')
    subprocess.run(['clang-18', '-O2', '-c', source, '-o', native], check=True)
    exports = export_fixture(tmp_path, output, kernel, supplied, native, entries)
    helper = next(e for e in exports if e['function'] == 'helper')
    assert helper['derived_section']
    assert helper['source_section'] in ('.init.text', '.ref.text')
    # Use the same upstream decoder builder as the host placement controls.
    from tools.aot.x86 import build_decoder
    from tests.toolchain import ROOT
    decoder = tmp_path/'decoder.so'
    build_decoder(ROOT/'kernel', ROOT/'.build/kernel-x86_64', decoder)
    placed, _ = place(exports, native, {'boot': '.init.text', 'resident': '.ref.text'}, decoder, tmp_path/'placed')
    assert next(e for e in placed if e['function'] == 'helper')['section'] == '.text.helper'
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=placed, decoder=decoder)
    from tools.aot.link import read_tiers
    assert next(r for r in read_tiers(tmp_path/'tiers.csv') if r['function'] == 'untouched')['tier'] == 'native'
    execute_pair(tmp_path, output, kernel, native, linked,
        '#include <stdio.h>\nextern long boot(void),resident(void);\n'
        'extern long untouched(long),native_jump(long),native_loop(long),native_jecxz(long);\n'
        'int main(void){if(boot()!=18||resident()!=24||untouched(0)!=18||untouched(1)!=31||'
        'native_jump(0)!=18||native_loop(2)!=18||native_loop(1)!=31||'
        'native_jecxz(0x100000000L)!=24||native_jecxz(1)!=31)return 1;'
        'puts("shared helper matches native");return 0;}\n')


@pytest.mark.guest
def test_reused_source_package_closes_callees_before_jit(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    if not supplied:
        pytest.skip('provide --symbol-export-driver for the current source-export guest')
    from tools.aot.test_census import prepare_retained_source_provider
    native, previous, prepared = prepare_retained_source_provider(tmp_path)
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'retained-source-providers'
    output.mkdir(parents=True, exist_ok=True)
    entries = json.loads((prepared/'entries.json').read_text())
    exports = export_fixture(tmp_path, output, kernel, supplied, native, entries)
    assert {'root', 'helper'} <= {entry['function'] for entry in exports}
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked, r'''#include <stdio.h>
extern long root(long);
int main(void) {
 for(long x=-128;x<=128;x++)if(root(x)!=x*13+7)return 1;
 puts("retained source provider values agree");return 0;
}
''')


@pytest.mark.guest
def test_source_constant_pools_reach_the_image_link(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    if not supplied:
        pytest.skip('provide --symbol-export-driver for the current source-export guest')
    native, prepared = prepare_source_constant_pool(tmp_path, control=True,
        compiler=case_option(request, '--census-compiler'),
        codegen=case_option(request, '--pool-codegen'))
    # Original native data can remain local while a separately emitted pool
    # points to it. The weak original pointer supplies the differential arm.
    assembly = tmp_path/'private-native.S'
    assembly.write_text('''
.section .rodata,"a",@progbits
.type private_value,@object
private_value: .quad 19
.size private_value,8
.data
.weak pool_pointer
pool_pointer: .quad private_value
.weak pool_callback
pool_callback: .quad root
.section .note.GNU-stack,"",@progbits
''')
    private = tmp_path/'private-native.o'
    subprocess.run(['clang-18', '-c', assembly, '-o', private], check=True)
    with_private = tmp_path/'native-private.o'
    subprocess.run(['ld.lld-18', '-r', native, private, '-o', with_private], check=True)
    native = with_private
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'source-constant-pool'
    output.mkdir(parents=True, exist_ok=True)
    pools = json.loads((prepared/'export/pools.json').read_text())
    source_files = json.loads((prepared/'export/files.json').read_text())
    entries = [entry for entry in json.loads((prepared/'entries.json').read_text())
               if entry['target'] == 'root']
    exports = export_fixture(tmp_path, output, kernel, supplied, native, entries,
                             constant_pools=pools, pool_source_files=source_files)
    retained = Path(next(entry for entry in exports if entry['function']=='root')['data'])
    assert retained.parent == tmp_path/'objects'
    assert retained.read_bytes() == (prepared/'7/constants.o').read_bytes()
    assembly.write_text('''
.data
.globl pool_pointer
pool_pointer: .quad private_value
.globl pool_callback
pool_callback: .quad __ebpfos_native_address_726F6F74
.section .note.GNU-stack,"",@progbits
''')
    pointer_pool = tmp_path/'pointer-pool.o'
    subprocess.run(['clang-18', '-c', assembly, '-o', pointer_pool], check=True)
    combined = tmp_path/'combined-pools.o'
    subprocess.run(['ld.lld-18', '-r', retained, pointer_pool, '-o', combined], check=True)
    for entry in exports:
        if entry.get('data') == str(retained):
            entry['data'] = str(combined)
    # The exported JIT body must still link after its compiler scratch retires.
    import shutil
    prepared.rename(prepared.with_name(prepared.name+'-retained'))
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked, r'''#include <stdio.h>
extern unsigned long root(unsigned long);
extern const unsigned long *pool_pointer;
extern unsigned long (*pool_callback)(unsigned long);
int main(void) {
 if(*pool_pointer!=19 || pool_callback!=root || pool_callback(3)!=(63^(3*13)))return 2;
 const unsigned long values[]={5,17,31,63};
 for(unsigned long n=0;n<256;n++)if(root(n)!=(values[n&3]^(n*13)))return 1;
 puts("source constant pool values agree");return 0;
}
''')


@pytest.mark.guest
def test_register_call_views_do_not_replace_native_assembly_entries(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    compiler = case_option(request, '--source-compiler')
    codegen = case_option(request, '--codegen')
    if not supplied or not compiler or not codegen:
        pytest.skip('provide --symbol-export-driver, --source-compiler and --codegen')
    import csv
    from tools.aot.test_census import prepare_register_call_source
    native, prepared = prepare_register_call_source(tmp_path, compiler, codegen)
    kernel = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'register-entry'
    output.mkdir(parents=True, exist_ok=True)
    entries = json.loads((prepared/'entries.json').read_text())
    exports = export_fixture(tmp_path, output, kernel, supplied, native, entries)
    assert not any(entry['function'] == 'section_register_copy' for entry in exports)
    assert any(entry['function'] == '__ebpfos_asm_view_section_register_copy' for entry in exports)
    verdicts = list(csv.DictReader((tmp_path/'objects/functions.csv').open()))
    assert any(row['function'] == 'section_register_copy' and row['load_tier'] == 'native'
               and row['reason'] == 'jit_export_errno_95' for row in verdicts)
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked, r'''#include <stdio.h>
extern unsigned long section_register_caller(unsigned char *,const unsigned char *,unsigned long);
int main(void) {
 unsigned char source[32],to[32];
 for(unsigned long n=0;n<32;n++) {
  for(unsigned i=0;i<32;i++){source[i]=(unsigned char)(i*3+1);to[i]=0;}
  if(section_register_caller(to,source,n))return 1;
  for(unsigned i=0;i<32;i++)if(to[i]!=(i<n?source[i]:0))return 2;
  unsigned long left=n;
  asm volatile("call section_register_copy" : "+c"(left) : "D"(to),"S"(source)
               : "rax","r8","r9","memory","cc");
  if(left)return 3;
 }
 puts("native register entry and compiled call view agree");return 0;
}
''')


@pytest.mark.guest
def test_no_source_debug_info_exports_btf_and_calls_native(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    codegen = case_option(request, '--codegen')
    if not supplied or not codegen:
        pytest.skip('provide --symbol-export-driver and --codegen')
    compiler = (case_option(request, '--census-compiler') or case_option(request, '--source-compiler')
                or toolchain.path('test-aot-census_unit'))
    source, load, obj = (tmp_path/n for n in ('source.ll', 'load.bc', 'program.o'))
    source.write_text('target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'
        'target triple = "bpf"\n'
        'declare i64 @__sw_hweight64(i64) section ".ksyms"\n'
        'define i64 @root(i64 %x) section ".init.text" {\n'
        ' %n = call i64 @__sw_hweight64(i64 %x)\n ret i64 %n\n}\n')
    subprocess.run([compiler, source, 'root', load], check=True)
    subprocess.run([codegen, '-stack-size-section', '-filetype=obj', load, '-o', obj], check=True)
    assert any(section.name == '.BTF' for section in ELF(obj, machine=247).sections)
    native_c, native = tmp_path/'native.c', tmp_path/'native.o'
    native_c.write_text('__attribute__((noinline)) unsigned long __sw_hweight64(unsigned long x){\n'
        ' unsigned long n=0;while(x){n+=x&1;x>>=1;}return n;}\n'
        '__attribute__((section(".init.text"),noinline)) unsigned long root(unsigned long x){'
        'return __sw_hweight64(x);}\n')
    subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-c', native_c, '-o', native], check=True)
    output = request.config.getoption('--guest-results')/'no-source-debug-info'
    output.mkdir(parents=True, exist_ok=True)
    kernel = request.config.getoption('--kernel-image')
    exports = export_fixture(tmp_path, output, kernel, supplied, native,
        [dict(object=str(obj), program='__wk_load_test', target='root', tier='auto')])
    root = next(entry for entry in exports if entry['function'] == 'root')
    assert root['section'] == '.init.text.root'
    raw = ELF(Path(root['object']).with_name('raw-'+Path(root['object']).name))
    assert raw.sections[next(raw.functions())[2]].name == '.init.text.root'
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked,
        '#include <stdio.h>\nextern unsigned long root(unsigned long);\n'
        'int main(void){unsigned long x=0x123456789abcdefUL;for(int i=0;i<1024;i++){'
        'x^=x<<13;x^=x>>7;x^=x<<17;if(root(x)!=(unsigned long)__builtin_popcountl(x))return 1;}'
        'puts("LLVM physical BTF and native call agree without source debug info");return 0;}\n')


@pytest.mark.guest
def test_guest_constant_import_executes_original_initializer(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    codegen = case_option(request, '--codegen')
    if not supplied or not codegen:
        pytest.skip('provide --symbol-export-driver and --codegen')
    compiler = (case_option(request, '--census-compiler') or case_option(request, '--source-compiler')
                or toolchain.path('test-aot-census_unit'))
    _, provider, providers, native_names, resolved = prepare_source_constant_import(tmp_path)
    # One provider supplies both kinds of pending external. Data preparation
    # must not consume the function body needed by the following body import.
    provider.write_text(provider.read_text() +
        '\ndefine i64 @retained_helper(i64 %x) {\n %v = mul i64 %x, 13\n ret i64 %v\n}\n')
    providers.write_text(json.dumps({**json.loads(providers.read_text()),
                                    'retained_helper': str(provider)}))
    source_c, source = tmp_path/'root.c', tmp_path/'root-debug.ll'
    source_c.write_text('extern const unsigned char literal[4] __attribute__((section(".ksyms")));\n'
                        'extern long retained_helper(long);\n'
                        'long root(long x){return literal[2]+retained_helper(x);}\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-S', '-emit-llvm',
                    source_c, '-o', source], check=True)
    subprocess.run([toolchain.path('test-aot-source_imports'), source, resolved,
                    providers, native_names], check=True)
    # Compile the native oracle independently from C, including its original
    # initializer and callee, rather than reusing the composed LLVM body.
    original = tmp_path/'native.c'
    original.write_text(source_c.read_text().replace(
        'extern const unsigned char literal[4] __attribute__((section(".ksyms")));',
        'const unsigned char literal[4]="abcd";') +
        'long retained_helper(long x){return x*13;}\n')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-c', original, '-o', native], check=True)
    optimized, load, obj = (tmp_path/n for n in ('optimized.bc', 'load.bc', 'program.o'))
    # Ordinary LLVM folding consumes the recovered initializer. No fabricated
    # native address, guest alias or run-time adapter supplies its value.
    subprocess.run(['opt-18', '-passes=default<O2>', resolved, '-o', optimized], check=True)
    subprocess.run([compiler, optimized, 'root', load], check=True)
    subprocess.run([codegen, '-stack-size-section', '-filetype=obj', load, '-o', obj], check=True)
    output = request.config.getoption('--guest-results')/'guest-source-constant'
    output.mkdir(parents=True, exist_ok=True)
    kernel = request.config.getoption('--kernel-image')
    exports = export_fixture(tmp_path, output, kernel, supplied, native,
        [dict(object=str(obj), program='__wk_load_test', target='root', tier='auto')])
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked,
        '#include <stdio.h>\nextern long root(long);\n'
        'int main(void){for(long x=-43;x<57;x++)if(root(x)!=x*13+99)return 1;'
        'puts("source constant agrees with original native initializer");return 0;}\n')


@pytest.mark.guest
def test_in_place_guest_import_closure_executes_compiled_callees(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    codegen = case_option(request, '--codegen')
    if not supplied or not codegen:
        pytest.skip('provide --symbol-export-driver and --codegen')
    from tests.toolchain import build
    from runtime.link.components import Components
    from runtime.link.image_source import compile_components
    native, units = prepare_opaque_source_units(tmp_path)
    component = dict(id='function:root', members=[row['function'] for row in json.loads(units.read_text())], entry_points=['root'],
                     entry_bindings=[dict(function='root', target='root')])
    options = dict(units=units, linker=toolchain.path('test-component_link-link'),
        driver=toolchain.path('test-whole_kernel-batch_driver'), packager=toolchain.path('test-component_link-native_component'),
        codegen=codegen)
    catalog = Components(dict(components=[component]))
    entries, exceptions = compile_components(catalog, None, tmp_path/'component', **options)
    assert not exceptions and [e['target'] for e in entries] == ['root']
    output = request.config.getoption('--guest-results')/'guest-import-closure'
    output.mkdir(parents=True, exist_ok=True)
    kernel = request.config.getoption('--kernel-image')
    exports = export_fixture(tmp_path, output, kernel, supplied, native, entries)
    assert any(e['function'] == 'helper' for e in exports)
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked,
        '#include <stdio.h>\nextern long root(long);\n'
        'unsigned long _copy_from_user(void *to,const void *from,unsigned long n){return 0;}\n'
        '_Bool is_vmalloc_addr(const void *p){return 0;}\n'
        'int main(void){for(long x=-41;x<53;x++)if(root(x)!=x*13+7)return 1;'
        'puts("compiled private-convention callee agrees with native");return 0;}\n')


@pytest.mark.guest
@pytest.mark.parametrize('kind', ['global', 'function', 'pic-global', 'pic-function'])
def test_optional_native_import_keeps_null_guard(request, tmp_path, kind):
    driver=case_option(request, '--symbol-export-driver')
    codegen=case_option(request, '--codegen')
    compiler=case_option(request, '--source-compiler')
    if not driver or not codegen or not compiler:
        pytest.skip('provide --symbol-export-driver, --codegen and --source-compiler')
    from tests.toolchain import build
    from tools.componentizer.whole_kernel.compile_source import compile_source
    kernel=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')/('weak-'+kind)
    output.mkdir(parents=True,exist_ok=True)
    pic=kind.startswith('pic-');kind=kind.removeprefix('pic-')
    source=tmp_path/'source.c'
    declaration=('extern unsigned long __section_optional_native __attribute__((weak));\n'
                 if kind=='global' else
                 'extern unsigned long __section_optional_native(void) __attribute__((weak));\n')
    expression=('&__section_optional_native ? __section_optional_native : 17'
                if kind=='global' else
                '__section_optional_native ? 23 : 17')
    source.write_text(declaration+'__attribute__((section(".init.text"),noinline)) '
        'unsigned long section_weak_import(void){return '+expression+';}\n')
    native,original,cut,load,obj=(tmp_path/n for n in ('native.o','source.bc','cut.bc','load.bc','program.o'))
    flags=['clang-18','-O2','-g','-mno-sse','-mno-sse2','-mno-mmx','-mno-80387']
    if pic:flags.append('-fpie')
    relocated='volatile unsigned long base=(unsigned long)__ehdr_start;if(!base)return 2;' if pic else ''
    subprocess.run([*flags,'-ffunction-sections','-c',source,'-o',native],check=True)
    subprocess.run([case_option(request, '--pahole', default='pahole'),'-J',native],check=True)
    subprocess.run([*flags,'-emit-llvm','-c',source,'-o',original],check=True)
    plan=tmp_path/'component.json'
    plan.write_text(json.dumps(dict(members=['section_weak_import'],entry_points=['section_weak_import'])))
    subprocess.run([toolchain.path('test-whole_kernel-trusted_component'),original,plan,cut],check=True)
    compiled=tmp_path/'compiled'
    rows=compile_source(cut,compiler,native,compiled,jobs=1)
    assert all(r['stage']=='compiled' for r in rows)
    unit=compiled/rows[0]['id']
    subprocess.run([toolchain.path('test-aot-census_unit'),unit/'lowered.bc','section_weak_import',load],check=True)
    subprocess.run([codegen,'-stack-size-section',load,'-o',obj],check=True)
    entries=export_fixture(tmp_path,output,kernel,driver,native,
        [dict(object=str(obj),program='__wk_load_test',target='section_weak_import',tier='auto')])
    linked=tmp_path/'linked.o';link(native,linked,tmp_path/'tiers.csv',replacements=entries)
    execute_pair(tmp_path,output,kernel,native,linked,
        '#include <stdio.h>\nextern char __ehdr_start[];\nextern unsigned long section_weak_import(void);\n'
        'int main(void){'+relocated+'if(section_weak_import()!=17)return 1;puts("optional native import retains source guard");return 0;}\n',pie=pic)
    # Export once while the weak import is absent, then let the final native
    # link supply it. Re-exporting against that definition would hide a lost
    # relocation in the first object.
    late=tmp_path/'late-defined';late.mkdir()
    definition=('unsigned long __section_optional_native=99;\n' if kind=='global'
                else 'unsigned long __section_optional_native(void){return 99;}\n')
    expected=99 if kind=='global' else 23
    execute_pair(late,output/'late-defined',kernel,native,linked,
        '#include <stdio.h>\nextern char __ehdr_start[];\nextern unsigned long section_weak_import(void);\n'+definition+
        'int main(void){'+relocated+'if(section_weak_import()!='+str(expected)+')return 1;'
        'puts("optional native import binds at the final link");return 0;}\n',pie=pic)


@pytest.mark.guest
def test_retained_native_dispatcher_exports_all_callee_bindings(request, tmp_path, *, control=None, native=None):
    control = control or case_option(request, '--dispatcher-control')
    native = native or case_option(request, '--native-object')
    driver=case_option(request, '--symbol-export-driver')
    if not control or not driver or not native:
        pytest.skip('provide --dispatcher-control, --symbol-export-driver and --native-object')
    control=Path(control)
    entry=json.loads((control/'entry.json').read_text())
    output=request.config.getoption('--guest-results')/'native-dispatcher'
    output.mkdir(parents=True,exist_ok=True)
    pools={'entry-0':str(control/'constants.o')} if (control/'constants.o').exists() else None
    exports=export_fixture(tmp_path,output,request.config.getoption('--kernel-image'),driver,native,
        [dict(object=str(control/'program.o'),program=entry['program'],target=entry['target'],tier='auto')],
        constant_pools=pools)
    assert any(r['function']==entry['target'] for r in exports)


@pytest.mark.guest
def test_native_irq_region_keeps_source_operations_at_export(request, tmp_path):
    driver=case_option(request, '--symbol-export-driver')
    codegen=case_option(request, '--codegen')
    compiler=case_option(request, '--source-compiler')
    if not driver or not codegen or not compiler:
        pytest.skip('provide --symbol-export-driver, --codegen and --source-compiler')
    from tests.toolchain import build
    from tools.componentizer.whole_kernel.compile_source import compile_source
    output=request.config.getoption('--guest-results')/'native-irq-region'
    output.mkdir(parents=True,exist_ok=True)
    source=tmp_path/'source.c'
    source.write_text(r'''__attribute__((section(".init.text"),noinline))
unsigned long section_irq_region(unsigned long value){
 unsigned long flags;
 asm volatile("pushfq; popq %0":"=r"(flags)::"memory");
 asm volatile("cli":::"memory");
 value^=42;
 if(flags&512)asm volatile("sti":::"memory");
 return value;
}
''')
    native,original,cut,load,obj=(tmp_path/n for n in ('native.o','source.bc','cut.bc','load.bc','program.o'))
    flags=['clang-18','-O2','-g','-mno-sse','-mno-sse2','-mno-mmx','-mno-80387']
    subprocess.run([*flags,'-ffunction-sections','-c',source,'-o',native],check=True)
    subprocess.run([case_option(request, '--pahole', default='pahole'),'-J',native],check=True)
    subprocess.run([*flags,'-emit-llvm','-c',source,'-o',original],check=True)
    plan=tmp_path/'component.json';plan.write_text(json.dumps(dict(members=['section_irq_region'],entry_points=['section_irq_region'])))
    subprocess.run([toolchain.path('test-whole_kernel-trusted_component'),original,plan,cut],check=True)
    compiled=tmp_path/'compiled';rows=compile_source(cut,compiler,native,compiled,jobs=1)
    assert all(r['stage']=='compiled' for r in rows)
    unit=compiled/rows[0]['id']
    subprocess.run([toolchain.path('test-aot-census_unit'),unit/'lowered.bc','section_irq_region',load],check=True)
    text=subprocess.check_output(['llvm-dis-18',load,'-o','-'],text=True)
    assert 'asm sideeffect "cli"' in text and 'asm sideeffect "sti"' in text
    subprocess.run([codegen,'-stack-size-section',load,'-o',obj],check=True)
    entries=export_fixture(tmp_path,output,request.config.getoption('--kernel-image'),driver,native,
        [dict(object=str(obj),program='__wk_load_test',target='section_irq_region',tier='auto')])
    assert any(e['function']=='section_irq_region' and e['section']=='.init.text.section_irq_region' for e in entries)


@pytest.mark.guest
def test_native_provider_assembly_does_not_enter_bpf(request, tmp_path):
    supplied = case_option(request, '--symbol-export-driver')
    codegen = case_option(request, '--codegen')
    if not supplied or not codegen:
        pytest.skip('provide --symbol-export-driver and --codegen')
    compiler = (case_option(request, '--census-compiler') or case_option(request, '--source-compiler')
                or toolchain.path('test-aot-census_unit'))
    root_c, provider_c = tmp_path/'root.c', tmp_path/'provider.c'
    body = '__attribute__((noinline)) long imported_body(long x){return x*13;}\n'
    root_c.write_text('extern long imported_body(long);\n'
        'long root(long x){return imported_body(x)+7;}\n')
    provider_c.write_text('__asm__("ret");\n'+body)
    root, provider = tmp_path/'root.bc', tmp_path/'provider.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                    root_c, '-o', root], check=True)
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', provider_c,
                    '-o', provider], check=True)
    native_parts = []
    for source in (root_c, provider_c):
        obj = source.with_suffix('.native.o')
        subprocess.run(['clang-18', '-O2', '-g', '-ffunction-sections', '-c', source,
                        '-o', obj], check=True)
        native_parts.append(obj)
    native = tmp_path/'native.o'
    subprocess.run(['ld.lld-18', '-r', *native_parts, '-o', native], check=True)
    names = tmp_path/'native.txt'; names.write_text('')
    providers = tmp_path/'providers.json'
    importer = toolchain.path('test-aot-source_imports')
    # A BPF provider owns its target assembly. Native and BPF providers reach
    # the same body importer; only the native assembly belongs to another ISA.
    control_c, control = tmp_path/'bpf-provider.c', tmp_path/'bpf-provider.bc'
    assembly = '.pushsection .BPF.provider.control,"",@progbits\n.byte 7\n.popsection'
    control_c.write_text('__asm__('+json.dumps(assembly)+');\n'+body)
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                    control_c, '-o', control], check=True)
    for label, source in (('bpf', control), ('native', provider)):
        providers.write_text(json.dumps({'imported_body': str(source)}))
        resolved = tmp_path/(label+'-resolved.bc')
        subprocess.run([importer, root, resolved, providers, names], check=True)
        direct = tmp_path/(label+'-direct.o')
        # Let the actual BPF assembler decide whether the imported module is
        # usable; no opcode filter or production validation precedes it.
        subprocess.run([codegen, '-stack-size-section', '-filetype=obj', resolved,
                        '-o', direct], check=True)
        if label == 'bpf':
            assert any(section.name == '.BPF.provider.control'
                       for section in ELF(direct, machine=247).sections)
    load, obj = tmp_path/'load.bc', tmp_path/'program.o'
    subprocess.run([compiler, tmp_path/'native-resolved.bc', 'root', load], check=True)
    subprocess.run([codegen, '-stack-size-section', '-filetype=obj', load, '-o', obj], check=True)
    output = request.config.getoption('--guest-results')/'native-provider-assembly'
    output.mkdir(parents=True, exist_ok=True)
    kernel = request.config.getoption('--kernel-image')
    exports = export_fixture(tmp_path, output, kernel, supplied, native,
        [dict(object=str(obj), program='__wk_load_test', target='root', tier='auto')])
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=exports)
    execute_pair(tmp_path, output, kernel, native, linked,
        '#include <stdio.h>\nextern long root(long);\n'
        'int main(void){for(long x=-41;x<53;x++)if(root(x)!=x*13+7)return 1;'
        'puts("native provider body agrees with original native");return 0;}\n')
