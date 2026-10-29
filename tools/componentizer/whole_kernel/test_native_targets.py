"""Real image BTF resolves native entries; a missing entry keeps the plan incomplete."""
import json
import subprocess

from tests.toolchain import build


def test_native_target_resolution(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('long native_entry(long x){return x*3;}')
    image = tmp_path/'image.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', source, '-o', image], check=True)
    entries, catalog, output = (tmp_path/(name+'.json') for name in ('entries', 'catalog', 'targets'))
    records = [dict(target='native_entry', object=str(image), program='load', tier='trusted')]
    entries.write_text(json.dumps(records))
    catalog.write_text(json.dumps(dict(functions=[dict(function='native_entry', native_definitions=['native_entry'])])))
    tool = build('whole_kernel/native_targets.cpp')
    subprocess.run([tool, image, entries, catalog, output], check=True)
    target = json.loads(output.read_text())
    assert not target['unbound']
    assert target['entries'][0]['target_btf_id'] > 0
    assert target['entries'][0]['source_function'] == 'native_entry'
    records.append(dict(target='missing', object='missing.o', program='missing', tier='trusted'))
    entries.write_text(json.dumps(records))
    result = subprocess.run([tool, image, entries, catalog, output])
    assert result.returncode == 1
    target = json.loads(output.read_text())
    assert target['unbound'] == [dict(source='missing', native_definitions=[], reason='native BTF entry missing')]


def test_native_import_preparation_uses_runtime_array_binding(tmp_path):
    source, image = tmp_path/'source.c', tmp_path/'native.c'
    source.write_text('extern const unsigned *const slots[32][4] __attribute__((section(".ksyms"))); '
                      'long native_entry(long x){return *slots[x&31][(x>>5)&3];}')
    obj, native = tmp_path/'source.o', tmp_path/'native.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', source, '-o', obj], check=True)
    entries, catalog, output = (tmp_path/(name+'.json') for name in ('entries', 'catalog', 'targets'))
    entries.write_text(json.dumps([dict(target='native_entry', object=str(obj), program='load', tier='trusted')]))
    catalog.write_text(json.dumps(dict(functions=[dict(function='native_entry', native_definitions=['native_entry'])])))
    tool = build('whole_kernel/native_targets.cpp')
    for count in [128, 127]:
        image.write_text('const unsigned *const slots['+str(count)+']; long native_entry(long x){return x;}')
        subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', image, '-o', native], check=True)
        result = subprocess.run([tool, native, entries, catalog, output])
        target = json.loads(output.read_text())
        if count == 128:
            assert result.returncode == 0 and not target['unbound']
            assert len(target['entries']) == 1
        else:
            assert result.returncode == 1 and not target['entries']
            assert target['unbound'][0]['imports'] == [
                dict(symbol='slots', reason='native BTF variable type incompatible')]


def test_native_function_imports_use_existing_loader_prototype_rules(tmp_path):
    source, image = tmp_path/'source.c', tmp_path/'native.c'
    obj, native = tmp_path/'source.o', tmp_path/'native.o'
    image.write_text('long imported(long a,long b){return a+b;} '
                     'long native_entry(long x){return x;}')
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', image, '-o', native], check=True)
    entries, catalog, output = (tmp_path/(name+'.json') for name in ('entries', 'catalog', 'targets'))
    entries.write_text(json.dumps([dict(target='native_entry', object=str(obj), program='load', tier='trusted')]))
    catalog.write_text(json.dumps(dict(functions=[])))
    tool = build('whole_kernel/native_targets.cpp')
    for prototype, expression, weak in [
        ('long,long', 'imported(x,3)', False),
        ('long', 'imported(x)', False),
        ('long', 'imported?imported(x):x', True),
    ]:
        source.write_text('extern long imported('+prototype+') __attribute__((section(".ksyms")'+
                          (',weak' if weak else '')+')); long native_entry(long x){return '+expression+';}')
        subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', source, '-o', obj], check=True)
        result = subprocess.run([tool, native, entries, catalog, output])
        target = json.loads(output.read_text())
        if weak or prototype == 'long,long':
            assert result.returncode == 0 and not target['unbound']
        else:
            assert result.returncode == 1 and not target['entries']
            assert target['unbound'][0]['imports'] == [
                dict(symbol='imported', reason='native BTF function prototype incompatible')]


def test_native_function_scalar_bridge_and_full_c_prototype(tmp_path):
    image = tmp_path/'native.c'
    image.write_text('struct record { long value; }; '
                     'long opaque(struct record *p){return p->value;} '
                     'long hidden(long x){return x;} '
                     'long hidden_impl(long x,long flags){return x+flags;} '
                     'long native_entry(long x){return x;}')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', image, '-o', native], check=True)
    source = tmp_path/'source.c'
    source.write_text('extern long opaque(void *) __attribute__((section(".ksyms"))); '
                      'extern long hidden(long,long) __attribute__((section(".ksyms"))); '
                      'long native_entry(long x){return opaque((void *)x)+hidden(x,3);}')
    obj = tmp_path/'source.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', source, '-o', obj], check=True)
    entries, catalog, output = (tmp_path/(name+'.json') for name in ('entries', 'catalog', 'targets'))
    entries.write_text(json.dumps([dict(target='native_entry', object=str(obj), program='load', tier='trusted')]))
    catalog.write_text(json.dumps(dict(functions=[])))
    subprocess.run([build('whole_kernel/native_targets.cpp'), native, entries, catalog, output], check=True)
    assert not json.loads(output.read_text())['unbound']
