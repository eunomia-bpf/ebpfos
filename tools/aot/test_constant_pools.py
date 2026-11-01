"""Constant pools retain layout, pointer relocations and real native link semantics."""
import struct
import subprocess
import json
import os
from pathlib import Path

import pytest

from tests.toolchain import build
from tools.aot.constant_pools import pool
from tools.aot.elf import ELF


def pool_codegen():
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the shared LLVM BPF backend')
    return compiler


def test_private_constant_layout_and_pointer_relocations(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
const char a[4]="abc";
const char b[4]="xyz";
const char *const address=a+2;
const void *root(unsigned n) {return n ? address : b;}
''')
    original = tmp_path/'source.o'
    compiler = pool_codegen()
    ir = tmp_path/'source.ll'
    subprocess.run(['clang-18','-g','-O1','-target','bpf','-S','-emit-llvm',source,'-o',ir],check=True)
    # The fixture explicitly supplies source address insignificance.
    lines = []
    for line in ir.read_text().splitlines():
        if line.startswith('@') and ' constant ' in line:
            line = line.replace('local_unnamed_addr', 'unnamed_addr')
            if 'unnamed_addr' not in line: line = line.replace(' constant ', ' unnamed_addr constant ', 1)
        lines.append(line)
    ir.write_text('\n'.join(lines)+'\n')
    subprocess.run([compiler,'--aot-pool-namespace=fixture',ir,'-o',original],check=True)
    before = ELF(original, machine=247)
    output, sidecar = tmp_path/'bound.o', tmp_path/'data.o'
    assert pool(original, output, sidecar)
    after = ELF(output, machine=247)
    assert [s.data for s in before.sections if s.header[2] & 4] == [s.data for s in after.sections if s.header[2] & 4]
    old_btf = next(s.data for s in before.sections if s.name == '.BTF')
    new_btf = next(s.data for s in after.sections if s.name == '.BTF')
    assert old_btf == new_btf
    assert output.read_bytes() == original.read_bytes()
    assert b'aot:constant-pool:' in new_btf
    data = ELF(sidecar)
    assert list(data.functions()) == []
    from tools.aot.sections import read_sections
    bindings = read_sections(original, '.BPF.aot.pools')
    locations = {}
    for sym, at in zip(before.symbols, before.symbol_sections):
        name = before.symbol_name(sym)
        if name in {'a', 'b', 'address'}:
            locations[name] = (bindings[before.sections[at].name], sym[4])
    main = tmp_path/'main.c'
    declarations = '\n'.join(f'extern const unsigned char p{i}[] __asm__("{symbol}");'
                              for i, (symbol, _) in enumerate(locations.values()))
    expr = {name: f'(p{i}+{offset})' for i, (name, (_, offset)) in enumerate(locations.items())}
    main.write_text(declarations+'\nint main(void) { return '+
        f"{expr['a']}[0]!='a' || {expr['b']}[2]!='z' || " +
        f"*(const char *const *){expr['address']} != (const char *){expr['a']}+2;"+'}\n')
    # COMDAT permits the pool to accompany every independently selected body.
    subprocess.run(['ld.lld-18', '-r', sidecar, sidecar, '-o', tmp_path/'combined.o'], check=True)
    subprocess.run(['clang-18', main, tmp_path/'combined.o', '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
    # Without source copy permission the compiler emits no pool binding.
    ir.write_text('\n'.join(line.replace('unnamed_addr ', '') if line.startswith('@') else line
                            for line in ir.read_text().splitlines())+'\n')
    identity = tmp_path/'identity.o'
    subprocess.run([compiler,'--aot-pool-namespace=identity',ir,'-o',identity],check=True)
    assert not pool(identity,tmp_path/'unchanged.o',tmp_path/'absent.o')
    assert not (tmp_path/'absent.o').exists()


def test_source_address_significance_controls_copying(tmp_path):
    source = tmp_path/'source.ll'
    source.write_text('''
@allowed = weak_odr unnamed_addr constant [4 x i8] c"abc\\00"
@identity = internal constant [4 x i8] c"xyz\\00"
@mutable = internal unnamed_addr global i32 7
''')
    output = subprocess.check_output([build('../aot/constant_names.cpp'), source], text=True)
    assert output.strip() == '["allowed"]'
    details = json.loads(subprocess.check_output([
        build('../aot/constant_names.cpp'), '--details', source]))
    assert details == dict(names=['allowed'], anonymous=False)


@pytest.mark.parametrize("with_pool", [True, False])
def test_preparation_reuses_one_directory_and_restarts_from_compiler_bytes(tmp_path, with_pool):
    from tools.aot.prepare_image_inputs import prepare
    compiler = pool_codegen()
    unit = tmp_path/'0'
    unit.mkdir()
    source = unit/'source.c'
    source.write_text('static const unsigned long table[]={5,17,31,63};\n' +
                      ('unsigned long root(unsigned n){return table[n&3];}\n' if with_pool else
                       'unsigned long root(unsigned n){return n*13;}\n'))
    subprocess.run(['clang-18', '-g', '-O1', '-target', 'bpf', '-emit-llvm', '-S',
                    source, '-o', unit/'load.bc'], check=True)
    # LLVM omits the private pool's object symbol. Its source still explicitly
    # permits copying; this is different from a private address-bearing object.
    bitcode = unit/'load.bc'
    bitcode.write_text(bitcode.read_text().replace('@table = internal', '@table = private'))
    subprocess.run(['llc-18', '-mtriple=bpf', '-stack-size-section', '-filetype=obj',
                    unit/'load.bc', '-o', unit/'program.o'], check=True)
    original = (unit/'program.o').read_bytes()
    assert not any(image.symbol_name(symbol) == 'table' for image in [ELF(unit/'program.o', machine=247)]
                   for symbol in image.symbols)
    (tmp_path/'entries.json').write_text(json.dumps([dict(object=str(unit/'program.o'),
        program='root', target='root', tier='auto')]))
    names = build('../aot/constant_names.cpp')
    prepare(tmp_path, names, {}, jobs=1, codegen=compiler)
    first = (unit/'program.o').read_bytes()
    assert (unit/'compiled.o').read_bytes() == original
    assert (unit/'constants.o').exists() == with_pool
    assert (b'aot:constant-pool:' in first) == with_pool
    if with_pool:
        from tools.componentizer.tests.test_abi_frame_types import btf_types
        types = btf_types(unit/'program.o')
        synthetic = [t for t in types.values() if t['kind']==14 and t['name'].startswith('__aot_pool_')]
        assert synthetic
        for variable in synthetic:
            array = types[variable['target']]
            assert array['kind']==3
            assert struct.unpack('<III', array['payload'])[2] == 32

    prepare(tmp_path, names, {}, jobs=1, codegen=compiler)
    assert (unit/'program.o').read_bytes() == first
    assert (unit/'compiled.o').read_bytes() == original
    assert not list(unit.glob('*.tmp.o'))


def test_image_link_resolves_shared_data_before_function_replacement(tmp_path):
    from tools.aot.link import link
    data = ELF.empty()
    section = data.add_section('.rodata.pool', struct.pack('<4Q', 5, 17, 31, 63),
                               flags=0x202, align=8)
    data.add_global('__aot_pool_metadata', section, size=32)
    signature = len(data.symbols)-1
    data.add_section('.group.pool', struct.pack('<II', 1, section), kind=17,
                     link=data.symtab, info=signature, align=4, entsize=4)
    sidecar = tmp_path/'constants.o'
    data.write(sidecar)
    native = tmp_path/'native.c'
    native.write_text('unsigned long first(unsigned long n){return n+1;}\n'
                      'unsigned long second(unsigned long n){return n+2;}\n')
    subprocess.run(['clang-18', '-O2', '-fno-asynchronous-unwind-tables', '-ffunction-sections', '-c', native,
                    '-o', tmp_path/'native.o'], check=True)
    manifest = []
    for name, factor in [('first', 13), ('second', 19)]:
        source = tmp_path/(name+'.c')
        source.write_text('extern const unsigned long __aot_pool_metadata[];\n'+
            f'unsigned long {name}(unsigned long n){{return __aot_pool_metadata[n&3]^(n*{factor});}}\n')
        obj = tmp_path/(name+'.o')
        subprocess.run(['clang-18', '-O2', '-fno-asynchronous-unwind-tables', '-ffunction-sections', '-c', source, '-o', obj], check=True)
        manifest.append(dict(function=name, object=str(obj), tier='trusted', data=str(sidecar)))
    combined = tmp_path/'image.o'
    link(tmp_path/'native.o', combined, tmp_path/'tiers.csv', replacements=manifest)
    main = tmp_path/'main.c'
    main.write_text('''
extern unsigned long first(unsigned long),second(unsigned long);
int main(void) {
 const unsigned long table[]={5,17,31,63};
 for(unsigned long n=0;n<4096;n++)
  if(first(n)!=(table[n&3]^(n*13))||second(n)!=(table[n&3]^(n*19)))return 1;
 return 0;
}
''')
    subprocess.run(['clang-18', main, combined, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)



def prepare_source_constant_pool(folder, *, control=False):
    import json
    from tools.aot.census import prepare as package
    from tools.aot.prepare_image_inputs import prepare as bind
    source = folder/'constant.c'
    source.write_text('static const unsigned long values[]={5,17,31,63};\n'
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
    rows = [dict(id='7', function='root', stage='compiled')]
    if control:
        other = census/'6'
        other.mkdir()
        (other/'lowered.bc').hardlink_to(unit/'lowered.bc')
        rows.insert(0, dict(id='6', function='control', stage='compiled'))
    (census/'compilation.json').write_text(json.dumps(rows))
    prepared = folder/'constant-inputs'
    package(census, native, prepared, build('../aot/census_unit.cpp'), '/usr/bin/llc-18', jobs=1)
    bind(prepared, build('../aot/constant_names.cpp'), {}, jobs=1, codegen=pool_codegen())
    return native, prepared


def test_prepared_export_keeps_source_constant_sidecars(tmp_path):
    import json
    from tools.aot.prepare import pool_labels
    native, prepared = prepare_source_constant_pool(tmp_path, control=True)
    assert json.loads((prepared/'pools.json').read_text())
    assert json.loads((prepared/'export/pools.json').read_text()) == {
        'entry-0':str(prepared/'6/constants.o'),
        'entry-1':str(prepared/'7/constants.o')}
    pools = json.loads((prepared/'export/pools.json').read_text())
    files = json.loads((prepared/'export/files.json').read_text())
    objects = json.loads((prepared/'pools.json').read_text())
    assert pool_labels(files, objects) == pools
    assert pool_labels(files, pools) == pools
    duplicate = dict(files)
    rows = Path(files['image.tsv']).read_text().splitlines()
    duplicate[rows[0].split('\t')[0]] = files[rows[1].split('\t')[0]]
    assert pool_labels(duplicate, pools) == pools
    # A subset uses the caller's known positions, without reading the plan.
    assert pool_labels(pools, [1]) == {'entry-0':str(prepared/'7/constants.o')}
    assert pool_labels(pools) == pools
    assert pool_labels(pools, [1, 0, 2]) == {
        'entry-0':str(prepared/'7/constants.o'), 'entry-1':str(prepared/'6/constants.o')}
    selected = dict(files)
    plan = tmp_path/'selected.tsv'
    plan.write_text(Path(files['image.tsv']).read_text().splitlines()[1]+'\n')
    selected['image.tsv'] = str(plan)
    assert pool_labels(selected, objects, source_files=files) == pool_labels(pools, [1])
    assert pool_labels(selected, pools, source_files=files) == pool_labels(pools, [1])


def test_distinct_constant_allocations_have_distinct_btf_sections(tmp_path):
    """Different ELF groups can have the same source section spelling."""
    compiler = pool_codegen()
    source = tmp_path/'groups.c'
    source.write_text('const unsigned long first[]={5,17,31,63};\n'
                      'const unsigned long second[]={7,19,37,67};\n'
                      'unsigned long root(unsigned long n){return first[n&3]^second[n&3];}\n')
    ir, obj = tmp_path/'groups.ll', tmp_path/'groups.o'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-S','-emit-llvm',
                    source,'-o',ir],check=True)
    lines = ir.read_text().splitlines()
    # Supply explicit LLVM address insignificance and separate COMDAT groups.
    # Omit global DI to exercise the compiler's byte-extent descriptions.
    for name, values in [('first',[5,17,31,63]),('second',[7,19,37,67])]:
        at = next(i for i,line in enumerate(lines) if line.startswith('@'+name+' ='))
        lines[at] = (f'@{name} = weak_odr unnamed_addr constant [4 x i64] ['+
            ', '.join('i64 '+str(v) for v in values)+
            '], section ".rodata", comdat($'+name+'), align 8')
    at = next(i for i,line in enumerate(lines) if line.startswith('@'))
    lines[at:at] = ['$first = comdat any','$second = comdat any']
    ir.write_text('\n'.join(lines)+'\n')
    subprocess.run([compiler,'--aot-pool-namespace=groups',ir,'-o',obj],check=True)
    image = ELF(obj,machine=247)
    from tools.aot.sections import read_sections
    from tools.componentizer.tests.test_abi_frame_types import btf_types
    bindings = read_sections(obj,'.BPF.aot.pools')
    assert len(bindings)==2
    types = btf_types(obj)
    for name in bindings:
        allocations = [s for s in image.sections if s.name==name]
        assert len(allocations)==1
        description = next(t for t in types.values() if t['kind']==15 and t['name']==name)
        assert description['count']==1
        variable,offset,size = struct.unpack('<III',description['payload'])
        assert offset==0 and size==len(allocations[0].data)==32
        array = types[types[variable]['target']]
        assert array['kind']==3 and struct.unpack('<III',array['payload'])[2]==32
    sidecar, unchanged = tmp_path/'constants.o', tmp_path/'unchanged.o'
    assert pool(obj,unchanged,sidecar)
    assert unchanged.read_bytes()==obj.read_bytes()
    subprocess.run(['ld.lld-18','-r',sidecar,sidecar,'-o',tmp_path/'joined.o'],check=True)
