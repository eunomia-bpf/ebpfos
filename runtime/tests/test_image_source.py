"""The source pipeline keeps component failures native and packages one transaction."""
import json
import subprocess

from runtime.link.components import Components
from runtime.link.image_source import compile_components
from tests.toolchain import build


def test_source_components_transaction(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('long native(long x){return x*3;} '
                      'long entry(long x){while(x>=64){__asm__("":"+rm"(x));x-=64;}return native(x)+7;}')
    ir = tmp_path/'source.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-fno-inline', '-emit-llvm', '-c', source, '-o', ir], check=True)
    components = [dict(id='function:'+name, members=[name], entry_points=[name], replaceable=True)
                  for name in ('native', 'entry', 'missing')]
    components.append(dict(id='function:holder', members=['holder'], entry_points=['holder'], replaceable=False))
    lower = build('plan/x86_ir_pass.cpp', plugin=True)
    output = tmp_path/'image'
    entries, native = compile_components(Components(dict(components=components)), ir, output,
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18', '-load-pass-plugin='+str(lower), '-passes=p-x86-lower,verify', '{input}', '-o', '{output}'],
        storage=['opt-18', '-passes=verify', '{input}', '-o', '{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),
        packager=build('component_link/native_component.cpp'), jobs=2)
    assert [e['target'] for e in entries] == ['native', 'entry']
    assert len({e['object'] for e in entries}) == 2
    assert [e['members'] for e in native] == [['missing'], ['holder']]
    assert len((output/'image.tsv').read_text().splitlines()) == 2
    assert json.loads((output/'entries.json').read_text()) == entries
    assert not list(output.glob('component-*/*.bc'))
    assert 'missing source member' in (output/'extract.log').read_text()
    # The entry object calls the separate native entry. It does not retain a
    # private copy of that other component's body or an added call adapter.
    symbols = subprocess.check_output(['llvm-nm-18', entries[1]['object']], text=True)
    assert any(line.split()==['U', 'native'] for line in symbols.splitlines())
    undefined = subprocess.check_output(['llvm-nm-18', '--undefined-only', entries[1]['object']], text=True)
    assert [line.split()[-1] for line in undefined.splitlines()] == ['native']


def test_source_section_prefix_stays_in_bpf_text(tmp_path):
    source = tmp_path/'source.ll'
    source.write_text('''
target triple = "bpf"
define i64 @entry(i64 %x) noinline !section_prefix !0 {
  ret i64 %x
}
define i32 @load(ptr %ctx) section "component/entry" {
  %value = call i64 @entry(i64 7)
  %result = trunc i64 %value to i32
  ret i32 %result
}
!0 = !{!"function_section_prefix", !"unlikely"}
''')
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry'], entry_points=['entry'])))
    output, obj = tmp_path/'output.bc', tmp_path/'output.o'
    subprocess.run([build('component_link/native_component.cpp'), '--ir', component,
                    source, output], check=True)
    subprocess.run(['llc-18', '-mtriple=bpf', '-filetype=obj', output, '-o', obj], check=True)
    symbols = subprocess.check_output(['llvm-objdump-18', '--syms', obj], text=True)
    entry = next(line.split() for line in symbols.splitlines() if line.split()[-1:] == ['entry'])
    assert entry[-3] == '.text'
