"""Minimal partitioning follows real IR calls and final native inline copies."""
import json
import os
from pathlib import Path
import subprocess
import pytest

from runtime.link.component_version import ComponentVersion

ROOT = Path(__file__).resolve().parents[2]


def test_private_callbacks_follow_their_storage_holders(tmp_path):
    source = ROOT/'runtime/tests/minimal_components_source.c'
    flags = ['clang-18', '-g', '-O2', '-DPOINTER_HOLDERS']
    subprocess.run([*flags, '-fno-pie', '-no-pie', source,
                    '-o', tmp_path/'native'], check=True)
    subprocess.run([tmp_path/'native'], check=True)
    subprocess.run([*flags, '-DSOURCE_IR', '-emit-llvm', '-c', source,
                    '-o', tmp_path/'source.bc'], check=True)
    catalog = json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc', tmp_path/'native', '--components']))
    by_root = {c['root_function']: c for c in catalog['components']}
    assert set(by_root) == {'rt_min_a', 'rt_min_b', 'rt_min_c'}
    for root in ('rt_min_a', 'rt_min_b'):
        component = by_root[root]
        assert set(component['members']) == {root, 'rt_min_bridge', 'rt_min_noinstr'}
        assert component['entry_points'] == [root]
        assert component['replaceable']
        assert component['open_indirect_calls']
    assert by_root['rt_min_c']['members'] == ['rt_min_c']


def test_minimal_partition_and_single_component_object(tmp_path):
    source = ROOT/'runtime/tests/minimal_components_source.c'
    subprocess.run(['clang-18','-g','-O2','-fno-pie','-no-pie',source,
                    '-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run(['clang-18','-g','-O2','-DSOURCE_IR','-emit-llvm','-c',source,
                    '-o',tmp_path/'source.bc'],check=True)
    catalog = json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    components = catalog['components']
    joined = next(c for c in components if c['id'] == 'function:rt_min_a')
    peer = next(c for c in components if c['id'] == 'function:rt_min_b')
    separate = next(c for c in components if 'rt_min_c' in c['members'])
    assert len(components) == 3
    assert set(joined['members']) == {'rt_min_a','rt_min_bridge','rt_min_noinstr'}
    assert joined['entry_points'] == ['rt_min_a']
    assert peer['entry_points'] == ['rt_min_b']
    assert set(peer['members']) == {'rt_min_b','rt_min_bridge','rt_min_noinstr'}
    for component in components:
        assert set(component['members']) == {component['root_function'], *component['private_members']}
    assert not (set(joined['private_members']) & {'rt_min_b','rt_min_c'})
    assert joined['entry_bindings'] == [dict(function=n,target=n) for n in joined['entry_points']]
    assert joined['replaceable'] and not joined['unbound_entries']
    assert joined['operations_tables'] == [dict(symbol='rt_min_operations',type='rt_min_table',path='')]
    assert joined['bindings'] == [dict(table='rt_min_operations',slot='first',function='rt_min_a')]
    assert peer['bindings'] == [dict(table='rt_min_operations',slot='second',function='rt_min_b')]
    assert any(name.endswith(':rt_min_inline') for name in joined['source_functions'])
    assert separate['members'] == separate['entry_points'] == ['rt_min_c']
    assert separate['replaceable']
    # A surviving inline holder missing from the BPF module must not disappear
    # from the replacement obligation.
    subprocess.run(['clang-18','-g','-O2','-fno-pie','-no-pie','-DNATIVE_INLINE_HOLDER',
                    source,'-o',tmp_path/'native-holder'],check=True)
    incomplete = json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native-holder','--components']))
    holder = next(c for c in incomplete['components'] if c['native_only_holders'])
    assert holder['native_only_holders'] == ['rt_min_native_holder']
    assert not holder['replaceable']
    assert 'rt_min_native_holder' in holder['members']
    assert 'rt_min_native_holder' in holder['entry_points']
    assert all(c['replaceable'] for c in incomplete['components'] if not c['native_only_holders'])
    subprocess.run(['clang-18','-g','-O2','-target','bpf' ,'-emit-llvm',
        '-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I/usr/include/x86_64-linux-gnu','-c',ROOT/'runtime/tests/minimal_components.bpf.c',
        '-o',tmp_path/'input.bc'],check=True)
    ComponentVersion.build(joined,tmp_path/'input.bc',work=tmp_path/'package',out=tmp_path/'component.o')
    ir = subprocess.check_output(['llvm-dis-18',tmp_path/'package/component.bc','-o','-'],text=True)
    definitions = [line for line in ir.splitlines() if line.startswith('define ')]
    assert len(definitions) == 4
    assert all('rt_min_c' not in line and 'rt_min_b(' not in line and '@third(' not in line for line in definitions)
    assert all('.noinstr.text' not in line for line in definitions)
    assert sum('section "component/' in line for line in definitions) == 1

    # Final native labels can differ while source declaration identities stay
    # unchanged. Keep the source members and bind the actual native symbols.
    subprocess.run(['clang-18','-g','-O2','-fno-pie','-no-pie','-DNATIVE_ENTRY_NAMES',
                    source,'-o',tmp_path/'native-names'],check=True)
    named = json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native-names','--components']))
    named = next(c for c in named['components'] if c['id'] == 'function:rt_min_a')
    assert named['entry_bindings'] == [dict(function='rt_min_a',target='rt_min_native_a')]
    ComponentVersion.build(named,tmp_path/'input.bc',work=tmp_path/'named',out=tmp_path/'named.o')
    with ComponentVersion(named,tmp_path/'named.o') as version:
        assert len(version.programs()) == 1
        assert version.verification()['global_members'] == 3

    with ComponentVersion(joined,tmp_path/'component.o') as version:
        assert version.tables() == [dict(name='rt_min_operations',fd=-1)]
        assert version.verification()['global_members'] == 3

    with pytest.raises(subprocess.CalledProcessError):
        ComponentVersion.build(holder,tmp_path/'input.bc',
                               work=tmp_path/'incomplete',out=tmp_path/'incomplete.o')
