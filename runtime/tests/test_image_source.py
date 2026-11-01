"""Host packaging diagnostics explicitly select stock LLVM.

Real C-entry execution uses the production backend in the KVM function check;
backend refusal is native, while preparation failures are pipeline bugs.
"""
import json
import subprocess
from pathlib import Path

import pytest
from runtime.link.pipeline import PipelineBug

from runtime.link.components import Components
from runtime.link.image_source import compile_components
from tests.toolchain import build


@pytest.mark.parametrize('direct_call', [False, True])
def test_source_holder_keeps_native_callback_address_import(tmp_path, direct_call):
    from tools.componentizer.tests.test_abi_frame_types import btf_types
    source=tmp_path/'holder.c'
    source.write_text('extern long native_callback(long); '
        'struct holder {long (*callback)(long);}; '
        'long initialize(struct holder *out) {out->callback=native_callback; return '+
        ('native_callback(7)' if direct_call else '0')+';}')
    ir=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',source,'-o',ir],check=True)
    # Clang emits no declaration DI for an address-only function use. The
    # source cut must still produce an ordinary relocatable native address.
    component=dict(id='function:initialize',members=['initialize'],entry_points=['initialize'])
    entries,native=compile_components(Components(dict(components=[component])),ir,tmp_path/'image',
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
        storage=['opt-18','-passes=verify','{input}','-o','{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),packager=build('component_link/native_component.cpp'), codegen='llc-18')
    assert not native
    types=btf_types(Path(entries[0]['object']))
    address=next(t for t in types.values() if t['kind']==14 and t['name'].startswith('__ebpfos_native_address'))
    assert types[address['target']]['kind']==10 and types[address['target']]['target']==0
    assert any(t['kind']==17 and t['name']=='ksym:name:native_callback' for t in types.values())
    assert any(t['kind']==12 and t['name']=='native_callback' for t in types.values())==direct_call


def test_source_aliases_bind_to_private_members_only(tmp_path):
    source=tmp_path/'aliases.c'
    source.write_text("""
    __attribute__((noinline)) long private_body(long x) {return x+7;}
    __attribute__((noinline)) long outside(long x) {return x+80;}
    extern __typeof__(private_body) private_alias __attribute__((alias("private_body")));
    extern __typeof__(private_body) private_chain __attribute__((alias("private_alias")));
    extern __typeof__(outside) outside_alias __attribute__((alias("outside")));
    extern __typeof__(private_body) weak_alias __attribute__((weak,alias("private_body")));
    extern __typeof__(private_body) weak_chain __attribute__((weak,alias("private_alias")));
    struct holder {long (*private_callback)(long),(*native_callback)(long),(*weak_callback)(long),(*weak_chain)(long);};
    __attribute__((noinline,optnone)) long root(struct holder *out,long x) {
     out->private_callback=private_chain;out->native_callback=outside_alias;
     out->weak_callback=weak_alias;out->weak_chain=weak_chain;
     return private_alias(x)+outside_alias(x);
    }
    """)
    ir=tmp_path/'source.bc'
    # Keep alias operands explicit; an optional optimizer can fold them first.
    subprocess.run(['clang-18','-target','bpf','-O2','-Xclang','-disable-llvm-passes','-g','-emit-llvm','-c',source,'-o',ir],check=True)
    component=dict(id='function:root',members=['root','private_body'],entry_points=['root'])
    entries,native=compile_components(Components(dict(components=[component])),ir,tmp_path/'image',
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
        storage=['opt-18','-passes=verify','{input}','-o','{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),packager=build('component_link/native_component.cpp'), codegen='llc-18')
    assert not native
    from tools.componentizer.tests.test_abi_frame_types import btf_types
    types=btf_types(Path(entries[0]['object']))
    tags={t['name'] for t in types.values() if t['kind']==17}
    assert {'ksym:name:outside_alias','ksym:name:weak_alias','ksym:name:weak_chain'} <= tags
    assert not {'ksym:name:private_alias','ksym:name:private_chain','ksym:name:private_body'} & tags
    symbols=subprocess.check_output(['llvm-nm-18',entries[0]['object']],text=True)
    assert any(line.split()[-1]=='private_body' and line.split()[-2].lower()=='t' for line in symbols.splitlines())


def test_source_components_transaction(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('long native(long x){return x*3;} '
                      'long entry(long x){while(x>=64){__asm__("":"+rm"(x));x-=64;}return native(x)+7;} '
                      'long holder(long x){return native(x)+8;}')
    ir = tmp_path/'source.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-fno-inline', '-emit-llvm', '-c', source, '-o', ir], check=True)
    components = [dict(id='function:'+name, members=[name], entry_points=[name], replaceable=True)
                  for name in ('native', 'entry')]
    components.append(dict(id='function:holder', root_function='holder',
                           members=['holder', 'native'], entry_points=[], replaceable=False))
    lower = build('plan/x86_ir_pass.cpp', plugin=True)
    output = tmp_path/'image'
    entries, native = compile_components(Components(dict(components=components)), ir, output,
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18', '-load-pass-plugin='+str(lower), '-passes=p-x86-lower,verify', '{input}', '-o', '{output}'],
        storage=['opt-18', '-passes=verify', '{input}', '-o', '{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),
        packager=build('component_link/native_component.cpp'), codegen='llc-18', jobs=2)
    assert [e['target'] for e in entries] == ['native', 'entry', 'holder']
    assert len({e['object'] for e in entries}) == 3
    assert not native
    assert len((output/'image.tsv').read_text().splitlines()) == 3
    assert json.loads((output/'catalog.json').read_text())['components'][-1]['entry_points'] == []
    assert json.loads((output/'entries.json').read_text()) == entries
    assert not list(output.glob('component-*/*.bc'))
    # The entry object calls the separate native entry. It does not retain a
    # private copy of that other component's body or an added call adapter.
    symbols = subprocess.check_output(['llvm-nm-18', entries[1]['object']], text=True)
    assert any(line.split()==['U', 'native'] for line in symbols.splitlines())
    undefined = subprocess.check_output(['llvm-nm-18', '--undefined-only', entries[1]['object']], text=True)
    assert [line.split()[-1] for line in undefined.splitlines()] == ['native']
    # Retained compiler products enter the same component packaging path.
    # The source extractor and lowering command must not run again.
    lowered = tmp_path/'lowered.bc'
    subprocess.run(['opt-18', '-load-pass-plugin='+str(lower), '-passes=p-x86-lower,verify',
                    ir, '-o', lowered], check=True)
    units = tmp_path/'units.tsv'
    rows = ['function\tunit\n']
    for name in ('native', 'entry', 'holder'):
        unit = tmp_path/(name+'.bc')
        subprocess.run(['llvm-extract-18', '--func='+name, lowered, '-o', unit], check=True)
        rows.append(name+'\t'+str(unit)+'\n')
    units.write_text(''.join(rows))
    cached = tmp_path/'retained'
    options = dict(units=units, linker=build('component_link/link.cpp'),
                   extractor=tmp_path/'must-not-run', lowering=[str(tmp_path/'must-not-run')],
                   driver=build('whole_kernel/batch_driver.cpp'),
                   packager=build('component_link/native_component.cpp'), codegen='llc-18')
    retained, native = compile_components(Components(dict(components=components)), None, cached, **options)
    assert not native and [e['target'] for e in retained] == ['native', 'entry', 'holder']
    assert retained[2]['members'] == ['holder', 'native']
    assert not (cached/'extract.json').exists()
    assert (cached/'component-2/compose.log').is_file()
    assert not (cached/'component-2/lower.log').exists()
    symbols = subprocess.check_output(['llvm-nm-18', retained[2]['object']], text=True)
    assert any(line.split()[-2:] == ['T', 'native'] for line in symbols.splitlines())
    units.write_text(''.join(rows[:-1]))
    with pytest.raises(PipelineBug, match='compose: pipeline bug'):
        compile_components(Components(dict(components=components)), None, tmp_path/'missing-unit', **options)
    assert not (tmp_path/'missing-unit/image.tsv').exists()
    # Consume the standard UNITS output directly, without another extraction
    # or a hand-maintained index. Earlier emission failure is not a filter.
    compiled = tmp_path/'compiled';compiled.mkdir()
    records = []
    for index, name in enumerate(('native', 'entry', 'holder')):
        directory = compiled/str(index);directory.mkdir()
        (directory/'lowered.bc').hardlink_to(tmp_path/(name+'.bc'))
        records.append(dict(id=str(index), function=name,
                            stage='codegen' if name=='native' else 'compiled'))
    manifest = compiled/'compilation.json';manifest.write_text(json.dumps(records))
    options['units'] = manifest
    composed, native = compile_components(Components(dict(components=components)), None,
                                         tmp_path/'from-manifest', **options)
    assert not native and [e['target'] for e in composed] == ['native', 'entry', 'holder']
    assert (tmp_path/'from-manifest/units.tsv').read_text().splitlines()[1].endswith('/0/lowered.bc')
    manifest.write_text(json.dumps(records[:-1]))
    with pytest.raises(PipelineBug, match='compose: pipeline bug'):
        compile_components(Components(dict(components=components)), None,
                           tmp_path/'missing-manifest-member', **options)
    assert not (tmp_path/'missing-manifest-member/image.tsv').exists()


def test_source_section_prefix_stays_in_bpf_text(tmp_path):
    source = tmp_path/'source.ll'
    source.write_text('''
target triple = "bpf"
declare i64 @unsupported(i64) "dontcall-error"="inline helper needs a constant"
@llvm.used = appending global [1 x ptr] [ptr @observed_inline], section "llvm.metadata"
define internal i64 @inline_only(i64 %x) alwaysinline {
  %ok = icmp eq i64 %x, 7
  br i1 %ok, label %constant, label %unknown
constant:
  ret i64 1
unknown:
  %bad = call i64 @unsupported(i64 %x)
  ret i64 %bad
}
define i64 @observed_inline(i64 %x) alwaysinline { ret i64 %x }
define i64 @entry_inline(i64 %x) alwaysinline section "component/entry_inline" { ret i64 %x }
define i64 @entry(i64 %x) noinline !section_prefix !0 {
  %one = call i64 @inline_only(i64 7)
  %result = add i64 %x, %one
  ret i64 %result
}
define i32 @load(ptr %ctx) section "component/entry" {
  %value = call i64 @entry(i64 7)
  %result = trunc i64 %value to i32
  ret i32 %result
}
!0 = !{!"function_section_prefix", !"unlikely"}
''')
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['entry','inline_only','observed_inline','entry_inline'], entry_points=['entry','entry_inline'])))
    output, obj = tmp_path/'output.bc', tmp_path/'output.o'
    subprocess.run([build('component_link/native_component.cpp'), '--ir', component,
                    source, output], check=True)
    subprocess.run(['llc-18', '-mtriple=bpf', '-filetype=obj', output, '-o', obj], check=True)
    symbols = subprocess.check_output(['llvm-objdump-18', '--syms', obj], text=True)
    entry = next(line.split() for line in symbols.splitlines() if line.split()[-1:] == ['entry'])
    assert entry[-3] == '.text'
    emitted=subprocess.check_output(['llvm-nm-18',obj],text=True)
    assert 'inline_only' not in emitted and 'unsupported' not in emitted
    for retained in ['observed_inline','entry_inline']:
        assert any(line.split()[-1:] == [retained] for line in emitted.splitlines())


def test_shared_member_republishes_all_private_holders(tmp_path):
    import pytest
    source = tmp_path/'shared.c'
    source.write_text('extern long unsupported(long) __attribute__((error("inline helper needs a constant"))); '
                      'static __attribute__((always_inline)) inline long inline_only(long x){if(x==7)return 1;return unsupported(x);} '
                      'static __attribute__((noinline)) long shared(long x){return x+inline_only(7);} '
                      'long first(long x){return shared(x)+2;} '
                      'long second(long x){return shared(x)+3;}')
    ir = tmp_path/'shared.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', ir], check=True)
    components = [dict(id='function:'+name, members=[name, 'shared', 'inline_only'],
                       source_functions=[name, 'shared', 'inline_identity'],
                       entry_points=[name], replaceable=True) for name in ('first', 'second')]
    lower = build('plan/x86_ir_pass.cpp', plugin=True)
    options = dict(extractor=build('whole_kernel/trusted_component.cpp'),
                   lowering=['opt-18', '-load-pass-plugin='+str(lower), '-passes=p-x86-lower,verify', '{input}', '-o', '{output}'],
                   storage=['opt-18', '-passes=default<O2>,verify', '{input}', '-o', '{output}'],
                   driver=build('whole_kernel/batch_driver.cpp'),
                   packager=build('component_link/native_component.cpp'), codegen='llc-18', jobs=2)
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
        assert 'inline_only' not in symbols and 'unsupported' not in symbols
    # Discovery's old publication estimate cannot suppress compilation.
    components[1]['replaceable'] = False
    compiled, native = compile_components(Components(dict(components=components)), ir,
                                         tmp_path/'estimated-unreplaceable',
                                         changed_members=['shared'], **options)
    assert len(compiled) == 2 and not native
    # A real missing source body still cannot publish a partial update.
    components[1]['members'].append('missing')
    with pytest.raises(PipelineBug, match='extract: pipeline bug'):
        compile_components(Components(dict(components=components)), ir, tmp_path/'refused',
                           changed_members=['shared'], **options)
    assert not (tmp_path/'refused/image.tsv').exists()


def test_catalog_extraction_preserves_components_across_context_refresh(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
    long state;
    __attribute__((noinline,btf_decl_tag("loop:kernel_protocol")))
    long native(long *p __attribute__((btf_decl_tag("arg:nonnull")))) { return *p; }
    __attribute__((noinline)) long zero(void) { return state; }
    __attribute__((noinline)) long member(long x) { return native(&state)+zero()+x; }
    long entry(long x) { return member(x)+7; }
    ''')
    ir = tmp_path/'source.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    component = dict(id='function:entry', members=['entry','member'], entry_points=['entry'], replaceable=True)
    catalog = tmp_path/'catalog.json'
    catalog.write_text(json.dumps(dict(components=[component] * 513)))
    output = tmp_path/'cut'
    subprocess.run([build('whole_kernel/trusted_component.cpp'), '--catalog', ir, catalog, output], check=True)
    statuses = json.loads((output/'source-status.json').read_text())
    assert len(statuses) == 513 and all(s['returncode'] == 0 for s in statuses)
    assert (output/'component-0/source.bc').read_bytes() == (output/'component-512/source.bc').read_bytes()
    text = subprocess.check_output(['llvm-dis-18', output/'component-0/source.bc', '-o', '-'], text=True)
    assert '"arg:nonnull"' in text and '"loop:kernel_protocol"' in text


def test_missing_native_target_reaches_the_execution_image(tmp_path):
    import pytest
    from runtime.link.image_source import prepare_components
    image_source = tmp_path/'image.c'
    image_source.write_text('long first(long x){return x;} long third(long x){return x+1;}')
    image = tmp_path/'image.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-fstack-size-section',
                    '-c', image_source, '-o', image], check=True)
    components = [dict(id='pair', members=['first', 'second'], entry_points=['first', 'second']),
                  dict(id='other', members=['third'], entry_points=[])]
    catalog = Components(dict(components=components, functions=[]))
    entries = [dict(object=str(image), program=n, target=n, tier='trusted')
               for n in ('first', 'second')]
    other = tmp_path/'other.o'
    other.write_bytes(image.read_bytes())
    entries.append(dict(object=str(other), program='third', target='third', tier='trusted'))
    resolver = build('whole_kernel/native_targets.cpp')

    def inputs(directory):
        directory.mkdir()
        (directory/'catalog.json').write_text(json.dumps(catalog.catalog))
        (directory/'programs.json').write_text(json.dumps(entries))
        return directory

    output = inputs(tmp_path/'prepared')
    resolved, native = prepare_components(catalog, entries, [], output,
                                         target_resolver=resolver, image_btf=image)
    assert [e['target'] for e in resolved] == ['first', 'second', 'third']
    assert not native
    assert len((output/'image.tsv').read_text().splitlines()) == 3
    assert json.loads((output/'targets.json').read_text())['unbound'][0]['source'] == 'second'
    resolved, native = prepare_components(catalog, entries, [], inputs(tmp_path/'update'),
                           target_resolver=resolver, image_btf=image, require_all=True)
    assert not native and len(resolved) == 3
    with pytest.raises(PipelineBug, match='targets: pipeline bug'):
        prepare_components(catalog, entries, [], inputs(tmp_path/'bad-image'),
                           target_resolver=resolver, image_btf=tmp_path/'absent.btf')
    error = json.loads((tmp_path/'bad-image/targets.pipeline-bug.json').read_text())
    assert error['outcome'] == 'pipeline_bug' and error['returncode'] != 0


def test_private_abi_inventory_selects_all_holders_and_excludes_entries(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
typedef unsigned long word;
__attribute__((noinline)) static word helper(word a,word b,word c,word d,word e,word f,_Bool reverse){return reverse?a-b-c-d-e-f:a+b+c+d+e+f;}
word entry(word a,word b,word c,word d,word e,word f){return helper(a,b,c,d,e,f,0);}
word peer(word a,word b,word c,word d,word e,word f){return helper(a,b,c,d,e,f,0)+1;}
word plain(word x){return x+7;}
''')
    ir=tmp_path/'source.bc'
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',ir],check=True)
    components=[dict(id=name,members=[name,'helper'] if name in ('entry','peer') else [name],
                     entry_points=[name],replaceable=True) for name in ('entry','peer','plain','helper')]
    catalog=tmp_path/'catalog.json';catalog.write_text(json.dumps(dict(components=components,scope='complete fixture')))
    output=tmp_path/'affected.json'
    subprocess.run([build('whole_kernel/component_rebuild_inventory.cpp'),'private-parameters',ir,catalog,output],check=True)
    selected=json.loads(output.read_text())
    assert [c['id'] for c in selected['components']]==['entry','peer']
    assert selected['scope']=='complete fixture'


def test_native_data_compatibility_is_left_to_the_execution_image(tmp_path):
    from runtime.link.image_source import prepare_components
    def object_file(name, source):
        path = tmp_path/(name+'.c');path.write_text(source)
        output = tmp_path/(name+'.o')
        subprocess.run(['clang-18','-target','bpf','-O2','-g','-fstack-size-section',
                        '-c',path,'-o',output],check=True)
        return output
    image = object_file('native','long rows[6]; long first(long x){return x;} '
                        'long second(long x){return x;} long third(long x){return x;}')
    # Equal-size flattened array views share storage. This negative needs
    # a different extent, regardless of the producer's array dimensions.
    bad = object_file('nested','extern long rows[2][4] __attribute__((section(".ksyms"))); '
                      'long first(long x){return rows[x&1][0];} '
                      'long second(long x){return rows[x&1][1];}')
    good = object_file('flat','extern long rows[6] __attribute__((section(".ksyms"))); '
                       'long third(long x){return rows[x&1];}')
    catalog = Components(dict(components=[
        dict(id='pair',members=['first','second'],entry_points=['first','second']),
        dict(id='other',members=['third'],entry_points=['third'])]))
    entries = [dict(object=str(bad),program=name,target=name,tier='trusted')
               for name in ('first','second')]
    entries.append(dict(object=str(good),program='third',target='third',tier='trusted'))
    resolved,native = prepare_components(catalog,entries,[],tmp_path/'prepared',
        target_resolver=build('whole_kernel/native_targets.cpp'),image_btf=image)
    assert [e['target'] for e in resolved]==['first','second','third']
    assert not native


def test_trusted_recursive_calls_are_retained_and_inventory_still_finds_cycles(tmp_path):
    source=tmp_path/'source.c'
    source.write_text('long b(long); long a(long x){return x?b(x-1)+1:x;} '
        'long b(long x){return x?a(x-1)+1:x;} '
        'long self(long x){return x?self(x-1)+1:x;} long plain(long x){return x+3;} '
        'long iterate(long (*callback)(long),long x){return callback(x);} '
        'long callback(long x){return iterate(callback,x);}')
    ir=tmp_path/'source.bc'
    subprocess.run(['clang-18','-O1','-fno-optimize-sibling-calls','-g','-emit-llvm','-c',source,'-o',ir],check=True)
    components=[dict(id=name,members=['a','b'] if name=='a' else [name],
                     entry_points=[name],replaceable=True) for name in ('a','b','self','plain','callback')]
    catalog=tmp_path/'catalog.json';catalog.write_text(json.dumps(dict(components=components)))
    selected=tmp_path/'recursive.json'
    subprocess.run([build('whole_kernel/component_rebuild_inventory.cpp'),'local-recursion',ir,catalog,selected],check=True)
    assert [c['id'] for c in json.loads(selected.read_text())['components']]==['a','self','callback']
    out=tmp_path/'extracted'
    subprocess.run([build('whole_kernel/trusted_component.cpp'),'--catalog',ir,catalog,out],check=True)
    assert [r['returncode'] for r in json.loads((out/'source-status.json').read_text())]==[0,0,0,0,0]
    assert (out/'component-0/source.bc').exists()
    assert (out/'component-1/source.bc').exists()


def test_native_import_presence_is_left_to_the_execution_image(tmp_path):
    from runtime.link.image_source import prepare_components
    def object_file(name, source):
        path=tmp_path/(name+'.c');path.write_text(source);out=tmp_path/(name+'.o')
        subprocess.run(['clang-18','-target','bpf','-O2','-g','-fstack-size-section',
                        '-c',path,'-o',out],check=True)
        return out
    image=object_file('native','long present(long x){return x;} '
        'long first(long x){return x;} long second(long x){return x;}')
    bad=object_file('strong','extern long absent(long) __attribute__((section(".ksyms"))); '
        'long first(long x){return absent(x);}')
    good=object_file('weak','extern long optional(long) __attribute__((weak,section(".ksyms"))); '
        'extern long present___flavor(long) __attribute__((section(".ksyms"))); '
        'long second(long x){return optional?optional(x):present___flavor(x);}')
    catalog=Components(dict(components=[dict(id=name,members=[name],entry_points=[name])
                                       for name in ('first','second')]))
    entries=[dict(object=str(obj),program=name,target=name,tier='trusted')
             for obj,name in ((bad,'first'),(good,'second'))]
    resolved,native=prepare_components(catalog,entries,[],tmp_path/'prepared',
        target_resolver=build('whole_kernel/native_targets.cpp'),image_btf=image)
    assert [e['target'] for e in resolved]==['first','second']
    assert not native


def test_source_table_methods_reach_one_image_transaction(tmp_path):
    source = tmp_path/'callbacks.c'
    source.write_text('long first(long x){return x+11;} long second(long x){return x+22;}')
    ir = tmp_path/'callbacks.bc'
    subprocess.run(['clang-18','-target','bpf','-g','-O2','-emit-llvm','-c',source,'-o',ir],check=True)
    components = [dict(id='function:'+name,members=[name],entry_points=[name],
                       entry_bindings=[],operations_tables=[dict(symbol='callbacks',path='')],
                       bindings=[dict(table='callbacks',slot=slot,function=name)])
                  for name,slot in [('first','nested.first'),('second','other[1]')]]
    output = tmp_path/'image'
    entries,native = compile_components(Components(dict(components=components)),ir,output,
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
        storage=['opt-18','-passes=verify','{input}','-o','{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),
        packager=build('component_link/native_component.cpp'), codegen='llc-18')
    assert not native
    assert all(not e['text_target'] for e in entries)
    assert [e['operations_bindings'] for e in entries] == [c['bindings'] for c in components]
    assert all(row.split('\t')[-1]=='table' for row in (output/'image.tsv').read_text().splitlines())
    assert (output/'operations.tsv').read_text().splitlines() == [
        'object-0.o\tcallbacks\tnested.first\tfirst',
        'object-1.o\tcallbacks\tother[1]\tsecond']


def test_source_entry_bindings_publish_every_native_definition(tmp_path):
    source=tmp_path/'source.c'
    source.write_text('long entry(long x){return x+11;} '
                      'const struct callbacks {long(*call)(long);} callbacks={entry};')
    ir=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-g','-O2','-emit-llvm','-c',source,'-o',ir],check=True)
    component=dict(id='function:entry',members=['entry'],entry_points=['entry'],
                   entry_bindings=[dict(function='entry',target=name)
                                   for name in ('native_primary','native_peer')],
                   operations_tables=[dict(symbol='callbacks',path='')],
                   bindings=[dict(table='callbacks',slot='call',function='entry')])
    output=tmp_path/'image'
    entries,native=compile_components(Components(dict(components=[component])),ir,output,
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
        storage=['opt-18','-passes=verify','{input}','-o','{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),
        packager=build('component_link/native_component.cpp'), codegen='llc-18')
    assert not native
    assert [e['target'] for e in entries]==['native_primary','native_peer']
    assert all(e['text_target'] for e in entries)
    assert len({(e['object'],e['program']) for e in entries})==1
    rows=[line.split('\t') for line in (output/'image.tsv').read_text().splitlines()]
    assert [r[2] for r in rows]==['native_primary','native_peer']
    assert rows[0][:2]==rows[1][:2]
    assert (output/'operations.tsv').read_text().splitlines()==[
        'object-0.o\tcallbacks\tcall\tentry']
    data=Path(entries[0]['object']).read_bytes()
    assert b'component.target/native_primary\0' in data
    assert b'component.target/native_peer\0' in data


def test_table_callables_keep_native_identity_without_text_bindings(tmp_path):
    source=tmp_path/'methods.c'
    source.write_text('long method(long x){return x+1;}')
    ir=tmp_path/'methods.bc'
    subprocess.run(['clang-18','-target','bpf','-g','-O2','-emit-llvm','-c',source,'-o',ir],check=True)
    component=dict(id='operations:table',members=['method'],entry_points=['method'],
                   entry_bindings=[],callable_bindings=[dict(function='method',target='native_method')],
                   operations_tables=[dict(symbol='table',path='')],
                   bindings=[dict(table='table',slot='call',function='method')])
    output=tmp_path/'image'
    entries,native=compile_components(Components(dict(components=[component])),ir,output,
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
        storage=['opt-18','-passes=verify','{input}','-o','{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),packager=build('component_link/native_component.cpp'), codegen='llc-18')
    assert not native and len(entries)==1
    entry=entries[0]
    assert entry['target']=='method' and entry['text_target'] is False
    assert (output/'image.tsv').read_text().split('\t')[-1].strip()=='table'
    assert b'component.target/native_method\0' in Path(entry['object']).read_bytes()
    # Callable-name metadata must preserve the method's direct entry bytes.
    from tools.componentizer.tests.test_elf_types import sections
    legacy={k:v for k,v in component.items() if k!='callable_bindings'}
    before,_=compile_components(Components(dict(components=[legacy])),ir,tmp_path/'without-alias',
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
        storage=['opt-18','-passes=verify','{input}','-o','{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),packager=build('component_link/native_component.cpp'), codegen='llc-18')
    _,original=sections(Path(before[0]['object']).read_bytes())
    _,aliased=sections(Path(entry['object']).read_bytes())
    assert {n:d for n,(h,d) in original.items() if h[2]&4}=={
        n:d for n,(h,d) in aliased.items() if h[2]&4}


@pytest.mark.parametrize('renamed',[False,True])
def test_each_load_root_keeps_its_exact_source_callable(tmp_path,renamed):
    from tests.toolchain import ROOT, libbpf
    source=tmp_path/'methods.c';ir=tmp_path/'methods.bc'
    names=['renamed_first' if renamed else 'first','second']
    source.write_text(('long first(long) __asm__(\"renamed_first\");' if renamed else '')+
                      'long first(long x){return x+11;} long second(long x){return x+22;}')
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',source,'-o',ir],check=True)
    component=dict(id='operations:callbacks',members=names,
                   entry_points=names,entry_bindings=[])
    intake = {}
    if renamed:
        rows = ['function\tunit\n']
        for name in names:
            unit = tmp_path/(name+'.bc')
            subprocess.run(['llvm-extract-18', '--func='+name, ir, '-o', unit], check=True)
            rows.append(name+'\t'+str(unit)+'\n')
        units = tmp_path/'units.tsv';units.write_text(''.join(rows))
        intake = dict(units=units, linker=build('component_link/link.cpp'))
    entries,native=compile_components(Components(dict(components=[component])),ir,tmp_path/'image',
        extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
        storage=['opt-18','-passes=verify','{input}','-o','{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),packager=build('component_link/native_component.cpp'), codegen='llc-18', **intake)
    assert not native and {e['target'] for e in entries}==set(names)
    check=tmp_path/'check.c'
    check.write_text(r'''#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <assert.h>
#include <string.h>
int main(int argc,char **argv) {
 assert(argc==4);struct btf *types=btf__parse_elf(argv[1],0);assert(!libbpf_get_error(types));
 int root=btf__find_by_name_kind(types,argv[2],BTF_KIND_FUNC);
 int source=btf__find_by_name_kind(types,argv[3],BTF_KIND_FUNC);assert(root>0&&root==source);
 unsigned found=0;
 for(unsigned id=1;id<btf__type_cnt(types);++id) {
  const struct btf_type *tag=btf__type_by_id(types,id);if(!btf_is_decl_tag(tag))continue;
  const char *name=btf__name_by_offset(types,tag->name_off);
  if(strncmp(name,"component.entry/",16))continue;
  if(tag->type!=(unsigned)root)continue;
  assert(btf_decl_tag(tag)->component_idx==-1&&!strcmp(name+16,argv[3]));++found;
 }
 assert(found==1);btf__free(types);return 0;
}
''')
    binary=tmp_path/'check';library=libbpf()
    subprocess.run(['clang-18','-O2','-I'+str(ROOT/'kernel/tools/lib'),check,library,
                    '-lelf','-lz','-lzstd','-o',binary],check=True)
    for entry in entries:
        subprocess.run([binary,entry['object'],entry['program'],entry['target']],check=True)
