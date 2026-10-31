"""Source sections survive extraction, BPF emission and JIT collection."""
import csv
import gzip
from pathlib import Path
import subprocess

from tests.toolchain import build
from tools.aot.elf import ELF
from tools.aot.export import collect
from tools.aot.sections import read_sections, load_sections
from tools.aot.place_sections import body_section


FAMILIES = ('.init.text', '.exit.text', '.ref.text', '.noinstr.text', '.custom.text')


def test_explicit_subsection_spelling_is_retained():
    for section in ('.text.hot', '.text.unlikely', '.init.text.special',
                    '.exit.text.special', '.ref.text.special', '.noinstr.text.special'):
        assert body_section(section, 'body') == section


def test_shared_component_driver_keeps_source_sections(tmp_path):
    source, original, load, obj = (tmp_path/name for name in
                                 ('source.c', 'source.bc', 'load.bc', 'source.o'))
    source.write_text('\n'.join(
        f'__attribute__((section("{family}"), noinline)) long body_{i}(long x) {{return x+{i};}}'
        for i, family in enumerate(FAMILIES)))
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                    '-c', source, '-o', original], check=True)
    entries = tmp_path/'entries'
    entries.write_text(''.join(f'body_{i}\n' for i in range(len(FAMILIES))))
    subprocess.run([build('whole_kernel/batch_driver.cpp'), '--input', original,
                    '--entry-list', entries, '--trusted-entry', '--native-export-names',
                    '--out', load], check=True)
    subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', load, '-o', obj], check=True)
    assert read_sections(obj) == {f'body_{i}': family for i, family in enumerate(FAMILIES)}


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
    subprocess.run([build('whole_kernel/split.cpp'), '--input='+str(bitcode), '--out='+str(units)], check=True)
    entries = []
    for path in sorted(units.glob('*.bc')):
        text = subprocess.check_output(['llvm-dis-18', path, '-o', '-'], text=True)
        name = next(f'body_{i}' for i in range(len(FAMILIES)) if f'define dso_local i64 @body_{i}(' in text)
        load, obj = path.with_suffix('.load.bc'), path.with_suffix('.o')
        subprocess.run([build('../aot/census_unit.cpp'), path, name, load], check=True)
        subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section',
                        '-filetype=obj', load, '-o', obj], check=True)
        entries.append(dict(object=str(obj), program='__wk_load_test', target=name, tier='auto'))
    return native, entries


def test_source_sections_survive_backend_and_collection(tmp_path):
    native, entries = prepare_fixture(tmp_path)
    raw = tmp_path/'raw/run/objects'
    raw.mkdir(parents=True)
    (raw.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    records, files = [], {}
    plan = []
    for index, entry in enumerate(entries):
        name, path = entry['target'], Path(entry['object'])
        family = FAMILIES[int(name.split('_')[1])]
        assert read_sections(path) == {name: family}
        full_section = body_section(family, name)
        btf = next(s for s in ELF(path, machine=247).sections if s.name == '.BTF')
        assert ('aot:section:'+full_section+'\0').encode() in btf.data
        metadata = next(s for s in ELF(path, machine=247).sections if s.name == '.BPF.native_sections')
        assert metadata.header[2] == 0
        files[f'{index}.o'] = str(path)
        plan.append(f'{index}.o\t__wk_load_test\t{name}\tauto\t-')
        # Collector fixture: native x86 bytes with the JIT's offset metadata.
        # Real verifier/JIT export and execution have a separate KVM control.
        asm, obj = tmp_path/f'{index}.S', tmp_path/f'{index}.jit.o'
        asm.write_text(f'.text\n.globl {name}\n.type {name},@function\n{name}:\nret\n.size {name},.-{name}\n'
                       '.section .bpf.aot.offsets,"",@progbits\n.long 0\n')
        subprocess.run(['clang-18', '-c', asm, '-o', obj], check=True)
        (raw/(obj.name+'.gz')).write_bytes(gzip.compress(obj.read_bytes()))
        records.append(dict(program=f'entry-{index}', index=0, function=name, tier=1,
                            error=0, file=obj.name, bytes=obj.stat().st_size))
    with (tmp_path/'rows.csv').open('w') as stream:
        writer = csv.DictWriter(stream, records[0])
        writer.writeheader(); writer.writerows(records)
    (raw/'objects.csv.gz').write_bytes(gzip.compress((tmp_path/'rows.csv').read_bytes()))
    (raw/'loads.csv.gz').write_bytes(gzip.compress(
        ('function,tier,load_error,verified_error\n' + ''.join(
            f'{row["function"]},trusted,0,-13\n' for row in records)).encode()))
    plan_path = tmp_path/'image.tsv'
    plan_path.write_text('\n'.join(plan)+'\n')
    files['image.tsv'] = str(plan_path)
    result = collect(tmp_path/'raw', tmp_path/'collected', native, None, None,
                     sections=load_sections(files))
    for entry in result:
        expected = FAMILIES[int(entry['function'].split('_')[1])]
        if expected != '.custom.text': expected += '.'+entry['function']
        assert entry['section'] == expected
        obj = ELF(entry['object'])
        assert obj.sections[next(obj.functions())[2]].name == expected


def test_generated_helpers_inherit_their_owners_section(tmp_path):
    source, output = tmp_path/'helpers.ll', tmp_path/'load.bc'
    bodies = []
    for index, family in enumerate(FAMILIES):
        bodies.extend([
            f'define i64 @root_{index}(i64 %x) section "{family}" {{ %v = call i64 @helper_{index}(i64 %x)\nret i64 %v }}',
            f'define i64 @helper_{index}(i64 %x) {{ ret i64 %x }}'])
    bodies.extend([
        'define i64 @boot(i64 %x) section ".init.text" { %v = call i64 @shared(i64 %x)\nret i64 %v }',
        'define i64 @resident(i64 %x) #0 section ".text" { %v = call i64 @shared(i64 %x)\nret i64 %v }',
        'define i64 @shared(i64 %x) {ret i64 %x}',
        'define i64 @original(i64 %x) #0 {ret i64 %x}',
        'attributes #0 = { "ebpfos.native.section"=".text" }'])
    source.write_text('target triple = "bpf"\n'+'\n'.join(bodies))
    subprocess.run([build('../aot/census_unit.cpp'), source, 'root_0', output], check=True)
    obj = tmp_path/'helpers.o'
    subprocess.run(['llc-18', '-filetype=obj', output, '-o', obj], check=True)
    sections = read_sections(obj)
    derived = read_sections(obj, '.BPF.derived_sections')
    for index, family in enumerate(FAMILIES):
        assert sections[f'root_{index}'] == family
        assert sections[f'helper_{index}'] == family
        assert derived[f'helper_{index}'] == family
        assert f'root_{index}' not in derived
    assert sections['shared'] == '.text'
    assert sections['original'] == '.text'
    assert derived['shared'] == '.text'
    assert 'original' not in derived
    # Imported, previously packaged helpers must join their new callers too.
    caller = tmp_path/'caller.ll'
    caller.write_text('target triple = "bpf"\n'
        'declare i64 @helper_0(i64)\n'
        'define i64 @permanent(i64 %x) #0 { %v = call i64 @helper_0(i64 %x)\nret i64 %v }\n'
        'attributes #0 = { "ebpfos.native.section"=".text" }\n')
    merged, refreshed = tmp_path/'merged.bc', tmp_path/'refreshed.bc'
    subprocess.run(['llvm-link-18', output, caller, '-o', merged], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), merged, 'permanent', refreshed], check=True)
    subprocess.run(['llc-18', '-filetype=obj', refreshed, '-o', obj], check=True)
    assert read_sections(obj)['helper_0'] == '.text'
    assert read_sections(obj)['root_0'] == FAMILIES[0]
