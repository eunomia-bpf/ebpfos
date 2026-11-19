"""A discovered component replaces its unpatchable internal chain together."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import guest
from runtime.link.components import Components
from tools.aot.outputs import write_if_changed

ROOT = Path(__file__).resolve().parents[2]


def syscall_fixture(tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    source = tmp_path/'source.c'
    write_if_changed(source, """
#include <asm/unistd.h>
#define BODY __attribute__((noinline,optnone))
long helper(void *p);
BODY long root(void *p) { return helper(p) + 7; }
BODY long repeated(void *p) { return (long)p + 9; }
BODY long control(void *p) { return (long)p + 11; }
BODY long caller(void *p) { return root(p); }
long (*const sys_call_table[__NR_bpf+1])(void *) = {
 [1]=root, [2]=repeated, [3]=repeated, [__NR_bpf]=control
};
""")
    extra = tmp_path/'extra.c'
    write_if_changed(extra, '__attribute__((noinline,optnone)) long helper(void *p){return (long)p;}')
    extra_ir = tmp_path/'extra.bc'
    subprocess.run(['make','-f',str(ROOT/'runtime/measure/Makefile'),
                    'SYSCALL_FIXTURE='+str(tmp_path), 'syscall-assets'],check=True)
    native, ir = tmp_path/'native', tmp_path/'source.bc'
    # Both modules must carry conflicting flags; an implicit default would
    # silently miss the actual kernel/startup intake regression.
    plain = subprocess.run(['llvm-link-18',ir,extra_ir,'-o',tmp_path/'unmerged.bc'],
                           capture_output=True, text=True)
    assert plain.returncode and 'Code Model' in plain.stderr
    return ir, native, extra_ir


def check_syscall_components(default, viewed):
    entries = {row['symbol']:row for row in viewed['entries']}
    assert entries['root']['entry_kind'] == 'syscall'
    assert entries['root']['syscall_slot'] == 1
    # Duplicate and control syscall slots do not become syscall bindings;
    # private-page views can bind their ordinary instruction entries.
    assert entries['repeated']['entry_kind'] == entries['control']['entry_kind'] == 'native_instruction'
    assert next(row for row in default['entries'] if row['symbol']=='root')['entry_kind'] == 'missing_entry'
    components = {row['id']:row for row in viewed['components']}
    root = components['function:root']
    assert root['entry_bindings'] == [dict(function='root',target='root')]
    assert root['unbound_entries'] == []
    assert 'helper' not in root['private_members']
    assert components['function:helper']['entry_bindings'] == [dict(function='helper',target='helper')]
    assert 'root' in components['function:caller']['private_members']
    assert all(row['id'] != 'operations:sys_call_table' for row in viewed['components'])
    assert viewed['binding_scope'] == 'per-view'


@pytest.mark.guest
def test_private_callback_holders(request, tmp_path, *, supplied=None):
    supplied = supplied or request.config.getoption('--minimal-holders-inputs')
    if not supplied:
        pytest.skip('provide --minimal-holders-inputs for the reader and source/native inputs')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    raw = request.config.getoption('--guest-results')
    assert image and raw
    files = {name: inputs/name for name in ('reader', 'source.bc', 'native')}
    linked = subprocess.run(['ldd',str(inputs/'reader')],capture_output=True,text=True)
    for word in linked.stdout.split():
        if word.startswith('/'):
            files[word.lstrip('/')] = Path(word)
    syscall_ir, syscall_native, extra_ir = syscall_fixture(inputs/'syscalls')
    files.update({'syscall-source.bc': syscall_ir, 'syscall-native': syscall_native, 'extra-source.bc': extra_ir})
    guest(tmp_path, raw, image, files,
          '/native\necho "$?" > /output/native.rc\n'
          '/reader /source.bc /native --components > /output/components.json 2> /output/reader.stderr\n'
          'echo "$?" > /output/reader.rc\n'
          '/reader /syscall-source.bc /syscall-native --source-module /extra-source.bc --components > /output/syscall-default.json\n'
          'echo "$?" > /output/syscall-default.rc\n'
          '/reader /syscall-source.bc /syscall-native --source-module /extra-source.bc --task-view > /output/syscall-view.json\n'
          'echo "$?" > /output/syscall-view.rc\n', 'holders', memory_mib=2048,
          extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
          timeout_seconds=180, retire_staging=True, require_tsc=False)

    def read(name):
        return gzip.decompress((raw/'holders'/(name+'.gz')).read_bytes())

    assert read('native.rc').strip() == b'0'
    assert read('reader.rc').strip() == b'0', read('reader.stderr')
    for mode in ('default', 'view'):
        assert read('syscall-'+mode+'.rc').strip() == b'0'
    check_syscall_components(json.loads(read('syscall-default.json')),
                             json.loads(read('syscall-view.json')))
    catalog = Components.open(raw/'holders/components.json.gz').catalog
    assert catalog == json.loads(read('components.json'))
    # Exercise the bounded report on the same real ELF/IR and compare all
    # count rows, scalar component facts and the retained complete closure.
    report = inputs/'report-control'
    selected = Components.discover(inputs/'source.bc', inputs/'native', work=report,
        reader=inputs/'reader', report_source='/')
    expected = Components(catalog)
    with (report/'coverage.csv').open() as stream:
        actual = [{key: value if key == 'kind' else int(value) for key, value in row.items()}
                  for row in csv.DictReader(stream)]
    assert actual == expected.coverage()
    expected.report(tmp_path/'expected')
    with (report/'components.csv').open() as stream, (tmp_path/'expected/components.csv').open() as original:
        expected_details = list(csv.DictReader(original))
        actual_details = list(csv.DictReader(stream))
        assert [{key: row[key] for key in expected_details[0]} for row in actual_details] == expected_details
    candidates = [c for c in expected.list() if len(c['members']) > 1 and c['entry_points']]
    best = max(candidates, key=lambda c: (any(t['type'] == 'file_operations' for t in c.get('operations_tables', [])),
                                        len(c['members']), len(c['entry_points']), c['id']))
    selected_component, = selected.list()
    assert {key: value for key, value in selected_component.items() if key != 'operations_table_copy_barriers'} == {
        key: value for key, value in best.items() if key != 'operations_table_copy_barriers'}
    assert all(row['address_uses_analyzed'] is False
               for row in selected_component['operations_table_copy_barriers'])
    assert 'max_rss_kib=' in (report/'discovery-resource.txt').read_text()
    # Both binding scopes share one lazy source/ownership intake, including
    # configured extra modules with their original conflicting code models.
    both = inputs/'report-both-control'
    Components.discover(syscall_ir, syscall_native, work=both, reader=inputs/'reader',
        source_modules=[extra_ir], report_source='/', both_scopes=True)
    for folder, mode in [('components', 'default'), ('components-view', 'view')]:
        expected_scope = Components(json.loads(read('syscall-'+mode+'.json')))
        with (both/folder/'coverage.csv').open() as stream:
            observed_scope = [{key: value if key == 'kind' else int(value) for key, value in row.items()}
                              for row in csv.DictReader(stream)]
        assert observed_scope == expected_scope.coverage()
        selected_scope = Components.open(both/folder/'selection/catalog.json.gz').list()
        assert len(selected_scope) == 1
        original = expected_scope.get(selected_scope[0]['id'])
        for key in ('members', 'private_members', 'entry_points', 'entry_bindings', 'callable_bindings',
                    'imports', 'unbound_entries', 'replaceable', 'inline_ranges_complete'):
            assert selected_scope[0][key] == original[key]
    components = catalog['components']
    assert not any('__ebpfos_source_function_type_' in row['id'] or
                   '__ebpfos_source_decl_' in row['id'] for row in components)
    repeated = [member for component in components
                for member in component['members'] if member == 'rt_min_bridge']
    assert len(repeated) > 1 and all(member is repeated[0] for member in repeated)
    by_root = {c['root_function']: c for c in components if c['kind']=='function'}
    assert set(by_root) == {'rt_min_a', 'rt_min_b', 'rt_min_c'}
    for root in ('rt_min_a', 'rt_min_b'):
        assert set(by_root[root]['members']) == {root, 'rt_min_bridge', 'rt_min_noinstr'}
        assert by_root[root]['entry_points'] == [root]
        assert by_root[root]['entry_bindings'] == [dict(function=root,target=root)]
        assert not any(t['symbol']=='rt_min_held' for t in by_root[root]['operations_tables'])
        assert by_root[root]['replaceable']
        assert by_root[root]['open_indirect_calls']
    assert by_root['rt_min_c']['members'] == ['rt_min_c']
    storage=next(c for c in components if c['id']=='operations:rt_min_held')
    assert set(storage['private_members'])=={'rt_min_bridge','rt_min_noinstr'}
    assert storage['entry_points']==['rt_min_bridge','rt_min_noinstr']
    assert storage['entry_bindings']==[]
    assert {t['symbol'] for t in storage['operations_tables']}=={'rt_min_held'}


@pytest.mark.guest
def test_minimal_components(request, tmp_path, *, supplied=None):
    if not supplied:
        pytest.skip('set RT_MINIMAL_COMPONENTS_INPUTS')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    raw = request.config.getoption('--guest-results')
    assert image and raw
    raw.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free','-g'],text=True)
    (raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {name: inputs/source for name,source in {
        'controller':'controller','fixture.ko':'fixture.ko',
        'joined.o':'rt_min_a-1.o','changed.o':'rt_min_a-11.o','single.o':'rt_min_c-1.o'}.items()}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
attempt=0
while :; do
 /bin/busybox rmmod minimal_components_fixture >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
exit "$module_rc"
'''
    (raw/'config.json').write_text(json.dumps(dict(image=str(image), files={k:str(v) for k,v in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):
        return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:
        assert read(name+'.rc').strip() == '0',read(name+'.stderr')
    rows = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
