"""Constant pools retain layout, pointer relocations and real native link semantics."""
import struct
import subprocess
import json
from pathlib import Path

import pytest

from tests.toolchain import build
from tools.aot.constant_pools import pool
from tools.aot.elf import ELF


def test_private_constant_layout_and_pointer_relocations(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
const char a[4]="abc";
const char b[4]="xyz";
const char *const address=a+2;
const void *root(unsigned n) {return n ? address : b;}
''')
    original = tmp_path/'source.o'
    subprocess.run(['clang-18', '-g', '-O1', '-target', 'bpf', '-c', source, '-o', original], check=True)
    before = ELF(original, machine=247)
    output, sidecar = tmp_path/'bound.o', tmp_path/'data.o'
    assert pool(original, output, sidecar, {'a', 'b', 'address'}, 'fixture')
    after = ELF(output, machine=247)
    assert [s.data for s in before.sections if s.header[2] & 4] == [s.data for s in after.sections if s.header[2] & 4]
    old_btf = next(s.data for s in before.sections if s.name == '.BTF')
    new_btf = next(s.data for s in after.sections if s.name == '.BTF')
    old = struct.unpack_from('<HBBIIIII', old_btf)
    new = struct.unpack_from('<HBBIIIII', new_btf)
    assert new_btf[new[3]:new[3]+old[5]] == old_btf[old[3]+old[4]:old[3]+old[4]+old[5]]
    assert b'aot:constant-pool:' in new_btf
    data = ELF(sidecar)
    assert list(data.functions()) == []
    locations = {}
    for sym, at in zip(before.symbols, before.symbol_sections):
        name = before.symbol_name(sym)
        if name in {'a', 'b', 'address'}:
            locations[name] = (f'__aot_pool_fixture_{at}', sym[4])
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
    assert pool(original, tmp_path/'unchanged.o', tmp_path/'absent.o', set(), 'none') is False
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
    prepare(tmp_path, names, {}, jobs=1)
    first = (unit/'program.o').read_bytes()
    assert (unit/'compiled.o').read_bytes() == original
    assert (unit/'constants.o').exists() == with_pool
    assert (b'aot:constant-pool:' in first) == with_pool
    prepare(tmp_path, names, {}, jobs=1)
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
    bind(prepared, build('../aot/constant_names.cpp'), {}, jobs=1)
    return native, prepared


def test_prepared_export_keeps_source_constant_sidecars(tmp_path):
    import json
    from tools.aot.prepare import pool_labels
    native, prepared = prepare_source_constant_pool(tmp_path, control=True)
    assert json.loads((prepared/'pools.json').read_text())
    assert json.loads((prepared/'export/pools.json').read_text()) == {
        'entry-0':str(prepared/'6/constants.o'),
        'entry-1':str(prepared/'7/constants.o')}
    files = json.loads((prepared/'export/files.json').read_text())
    lines = Path(files['image.tsv']).read_text().splitlines()
    subset = tmp_path/'subset.tsv'
    subset.write_text(lines[1]+'\n')
    selected = {**files, 'image.tsv':str(subset)}
    for pools in [json.loads((prepared/'export/pools.json').read_text()),
                  json.loads((prepared/'pools.json').read_text())]:
        assert pool_labels(selected, pools, source_files=files) == {
            'entry-0':str(prepared/'7/constants.o')}
