"""Component cuts preserve native calls and their original debug prototypes."""
import json
import subprocess

import pytest

from tests.toolchain import build


@pytest.mark.parametrize('symbol', ['native', 'native___original'])
def test_source_component_import(tmp_path, symbol):
    source = tmp_path/'source.c'
    source.write_text(('long native(long *, unsigned long) __asm__("'+symbol+'");\n')+'''
    long native(long *p, unsigned long n) { long sum=0; while(n) sum+=p[--n]; return sum; }
    long entry(long *p, unsigned long n) { return native(p,n)+*p; }
    long unrelated(long *p) { return p[2]; }
    ''')
    before, after = tmp_path/'before.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-fno-inline', '-emit-llvm', '-c', source, '-o', before], check=True)
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry'], entry_points=['entry'])))
    subprocess.run([build('whole_kernel/trusted_component.cpp'), before, component, after], check=True)
    for name, path in [('before', before), ('after', after)]:
        subprocess.run(['llvm-extract-18', '--func=entry', path, '-o', tmp_path/(name+'.root.bc')], check=True)
    if symbol != 'native':
        # libbpf strips the added flavor to the exact original symbol. Compare
        # source instructions after normalizing only that relocation spelling.
        root = subprocess.check_output(['llvm-dis-18', tmp_path/'after.root.bc', '-o', '-'], text=True)
        normalized = tmp_path/'normalized.ll'
        normalized.write_text(root.replace('@native___original___ebpfos_compiler', '@native___original'))
        subprocess.run(['llvm-as-18', normalized, '-o', tmp_path/'after.root.bc'], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'before.root.bc', tmp_path/'after.root.bc'], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    declaration = next(line for line in text.splitlines() if line.startswith('declare ') and '@native' in line)
    assert 'section ".ksyms"' in declaration and '!dbg' in declaration
    if symbol != 'native':
        assert '@native___original___ebpfos_compiler(' in declaration
    assert '@unrelated' not in text
    load = tmp_path/'load.bc'
    subprocess.run([build('whole_kernel/batch_driver.cpp'), '--input', after, '--entry', 'entry',
                    '--trusted-entry', '--entry-section', 'socket', '--out', load], check=True)
    obj = tmp_path/'source.o'
    subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v4', '-stack-size-section', '-filetype=obj', load, '-o', obj], check=True)
    sections = subprocess.check_output(['llvm-readelf-18', '-S', obj], text=True)
    assert '.BTF' in sections
    relocations = subprocess.check_output(['llvm-readelf-18', '-r', obj], text=True)
    assert 'R_BPF_64_32' in relocations and 'native' in relocations
    assert '.maps' not in sections and '.data' not in sections


def test_component_keeps_internal_calls(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('long member(long x){return x*3;} long entry(long x){return member(x)+7;}')
    before, after = tmp_path/'before.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-fno-inline', '-emit-llvm', '-c', source, '-o', before], check=True)
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry','member'], entry_points=['entry'])))
    subprocess.run([build('whole_kernel/trusted_component.cpp'), before, component, after], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    assert 'define ' in text and '@member(' in text and 'section ".ksyms"' not in text


def test_specialized_native_import_keeps_physical_parameters(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
    static __attribute__((noinline)) long native(long unused, long x) { return x*3; }
    long entry(long x) { return native(7,x)+7; }
    ''')
    ir = tmp_path/'source.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry'], entry_points=['entry'])))
    result = subprocess.run([build('whole_kernel/trusted_component.cpp'), ir, component,
                             tmp_path/'after.bc'], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    text = subprocess.check_output(['llvm-dis-18', tmp_path/'after.bc', '-o', '-'], text=True)
    declaration = next(line for line in text.splitlines() if line.startswith('declare ') and '@native(' in line)
    assert 'fastcc' in declaration and declaration.count('i64') == 2
    assert 'section ".ksyms"' in declaration and '!ebpfos.source.value-abi' in declaration
    assert 'arg: 2' not in text
    subprocess.run(['opt-18', '-passes=verify', tmp_path/'after.bc', '-disable-output'], check=True)


def test_hidden_native_storage_declaration(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('__attribute__((visibility("hidden"))) long state; long entry(long x){return state+x;}')
    ir, output = tmp_path/'source.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry'], entry_points=['entry'])))
    subprocess.run([build('whole_kernel/trusted_component.cpp'), ir, component, output], check=True)
    subprocess.run(['opt-18', '-passes=verify', output, '-disable-output'], check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    declaration = next(line for line in text.splitlines() if line.startswith('@state ='))
    assert 'external' in declaration.split() and 'hidden' not in declaration


def test_optimized_entry_keeps_physical_interface(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
    static __attribute__((noinline)) long specialized(long unused, long x) { return x*3; }
    long caller(long x) { return specialized(7,x); }
    ''')
    ir = tmp_path/'source.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['specialized'], entry_points=['specialized'])))
    result = subprocess.run([build('whole_kernel/trusted_component.cpp'), ir, component,
                             tmp_path/'after.bc'], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    text = subprocess.check_output(['llvm-dis-18', tmp_path/'after.bc', '-o', '-'], text=True)
    definition = next(line for line in text.splitlines() if line.startswith('define ') and '@specialized(' in line)
    assert 'fastcc' in definition and definition.count('i64') == 2
    assert '!ebpfos.source.value-abi' in definition
    subprocess.run(['opt-18', '-passes=verify', tmp_path/'after.bc', '-disable-output'], check=True)


@pytest.mark.parametrize('declaration,body', [
    ('long native(long, ...);', 'return native(x, x+1, x+2);'),
    ('struct pair { long a,b; }; struct pair native(long);', 'return native(x).b;'),
    ('long native(long,long,long,long,long,long,long);', 'return native(x,2,3,4,5,6,7);'),
])
def test_component_import_accepts_census_abi_forms(tmp_path, declaration, body):
    source = tmp_path/'source.c'
    source.write_text(declaration + '\nlong entry(long x) {' + body + '}')
    before, after = tmp_path/'source.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', before], check=True)
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry'], entry_points=['entry'])))
    subprocess.run([build('whole_kernel/trusted_component.cpp'), before, component, after], check=True)
    for name, path in [('before', before), ('after', after)]:
        subprocess.run(['llvm-extract-18', '--func=entry', path, '-o', tmp_path/(name+'.root.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'before.root.bc', tmp_path/'after.root.bc'], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    assert 'section ".ksyms"' in next(line for line in text.splitlines() if line.startswith('declare ') and '@native(' in line)


def test_component_import_retains_source_contracts(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
    __attribute__((noinline, btf_decl_tag("loop:kernel_protocol")))
    long native(long *p __attribute__((btf_decl_tag("arg:nonnull")))) { return *p; }
    long entry(long *p) { return native(p)+1; }
    ''')
    before, after = tmp_path/'source.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', before], check=True)
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry'], entry_points=['entry'])))
    subprocess.run([build('whole_kernel/trusted_component.cpp'), before, component, after], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    assert '"arg:nonnull"' in text and '"loop:kernel_protocol"' in text
    assert 'retainedNodes:' in text and 'annotations:' in text
    subprocess.run(['opt-18', '-passes=verify', after, '-disable-output'], check=True)


@pytest.mark.parametrize('value', ['global', 'callback'])
def test_import_constant_formal_symbols_belong_to_the_cut(tmp_path, value):
    source = tmp_path/'source.c'
    bodies = {
        'global': 'static __attribute__((noinline)) long native(long *p,long x) { return *p+x; } '
                  'long entry(long x) { return native(&state,x)+7; }',
        'callback': '__attribute__((noinline)) long callback(long x) { return state+x; } '
                    'static __attribute__((noinline)) long native(long (*p)(long),long x) { return p(x)+1; } '
                    'long entry(long x) { return native(callback,x)+7; }',
    }
    source.write_text('long state;\n'+bodies[value])
    before, after = tmp_path/'source.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', before], check=True)
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry'], entry_points=['entry'])))
    subprocess.run([build('whole_kernel/trusted_component.cpp'), before, component, after], check=True)
    subprocess.run(['opt-18', '-passes=verify', after, '-o', tmp_path/'roundtrip.bc'], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    declaration = next(line for line in text.splitlines() if line.startswith('declare ') and '@native(' in line)
    assert '!ebpfos.native.constant-formals' in declaration
    assert ('@state' if value == 'global' else '@callback') in text
    for name, path in [('before', before), ('after', after)]:
        subprocess.run(['llvm-extract-18', '--func=entry', path, '-o', tmp_path/(name+'.root.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'before.root.bc', tmp_path/'after.root.bc'], check=True)


@pytest.mark.parametrize('kind', ['global', 'function'])
def test_optional_native_import_keeps_source_null_guard(tmp_path, kind):
    source=tmp_path/'weak.c'
    source.write_text(('extern long optional __attribute__((weak));\n'
        'long entry(void){return &optional ? optional : 17;}\n') if kind=='global' else
        ('extern long optional(void) __attribute__((weak));\n'
         'long entry(void){return optional ? optional() : 17;}\n'))
    before,cut=tmp_path/'source.bc',tmp_path/'cut.bc'
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',before],check=True)
    plan=tmp_path/'plan.json';plan.write_text(json.dumps(dict(members=['entry'],entry_points=['entry'])))
    subprocess.run([build('whole_kernel/trusted_component.cpp'),before,plan,cut],check=True)
    units=tmp_path/'units'
    subprocess.run([build('whole_kernel/batch_units.cpp'),'--input',cut,'--out',units],check=True)
    for label,path in [('cut',cut),('unit',units/'0.bc')]:
        optimized=tmp_path/(label+'.bc')
        subprocess.run(['opt-18','-passes=default<O2>',path,'-o',optimized],check=True)
        text=subprocess.check_output(['llvm-dis-18',optimized,'-o','-'],text=True)
        assert 'extern_weak' in text
        assert 'icmp' in text and 'null' in text
        main=tmp_path/'main.c';main.write_text('extern long entry(void);int main(void){return entry()!=17;}\n')
        subprocess.run(['clang-18',main,optimized,'-o',tmp_path/'check'],check=True)
        subprocess.run([tmp_path/'check'],check=True)
