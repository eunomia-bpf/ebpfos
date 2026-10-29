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


def test_shared_member_republishes_all_private_holders(tmp_path):
    import pytest
    source = tmp_path/'shared.c'
    source.write_text('static __attribute__((noinline)) long shared(long x){return x+1;} '
                      'long first(long x){return shared(x)+2;} '
                      'long second(long x){return shared(x)+3;}')
    ir = tmp_path/'shared.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    components = [dict(id='function:'+name, members=[name, 'shared'],
                       source_functions=[name, 'shared', 'inline_identity'],
                       entry_points=[name], replaceable=True) for name in ('first', 'second')]
    lower = build('plan/x86_ir_pass.cpp', plugin=True)
    options = dict(extractor=build('whole_kernel/trusted_component.cpp'),
                   lowering=['opt-18', '-load-pass-plugin='+str(lower), '-passes=p-x86-lower,verify', '{input}', '-o', '{output}'],
                   storage=['opt-18', '-passes=verify', '{input}', '-o', '{output}'],
                   driver=build('whole_kernel/batch_driver.cpp'),
                   packager=build('component_link/native_component.cpp'), jobs=2)
    output = tmp_path/'update'
    entries, native = compile_components(Components(dict(components=components)), ir, output,
                                         changed_members=['shared', 'inline_identity'], **options)
    assert [e['target'] for e in entries] == ['first', 'second']
    assert not native
    assert len({e['object'] for e in entries}) == 2
    assert len((output/'image.tsv').read_text().splitlines()) == 2
    for entry in entries:
        symbols = subprocess.check_output(['llvm-nm-18', entry['object']], text=True)
        assert any(line.split()[-2:] == ['T', 'shared'] for line in symbols.splitlines())
    # A refusal by one holder cannot publish a partial shared-member update.
    components[1]['replaceable'] = False
    with pytest.raises(ValueError, match='native or refused holders'):
        compile_components(Components(dict(components=components)), ir, tmp_path/'refused',
                           changed_members=['shared'], **options)
    assert not (tmp_path/'refused/image.tsv').exists()


def test_catalog_extraction_preserves_components_across_context_refresh(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('long entry(long x){return x+7;}')
    ir = tmp_path/'source.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    component = dict(id='function:entry', members=['entry'], entry_points=['entry'], replaceable=True)
    catalog = tmp_path/'catalog.json'
    catalog.write_text(json.dumps(dict(components=[component] * 513)))
    output = tmp_path/'cut'
    subprocess.run([build('whole_kernel/trusted_component.cpp'), '--catalog', ir, catalog, output], check=True)
    statuses = json.loads((output/'source-status.json').read_text())
    assert len(statuses) == 513 and all(s['returncode'] == 0 for s in statuses)
    assert (output/'component-0/source.bc').read_bytes() == (output/'component-512/source.bc').read_bytes()
