"""Real ELF controls for complete component table markers and member bindings."""
import copy
import errno
import os
from pathlib import Path
import subprocess
import pytest
from runtime.link.component_version import ComponentEpoch, ComponentVersion, build_library

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = dict(members=['rt_component_ioctl','rt_component_seek'],
    entry_points=['rt_component_ioctl','rt_component_seek'],
    operations_tables=[dict(symbol='rt_component_file_ops', path='')],
    bindings=[dict(table='rt_component_file_ops', slot='1', function='rt_component_seek'),
              dict(table='rt_component_file_ops', slot='2', function='rt_component_ioctl')])


@pytest.fixture(scope='module')
def artifacts(tmp_path_factory):
    work = tmp_path_factory.mktemp('component-tables')
    kernel = Path(os.environ.get('RT_COMPONENT_SDK', str(ROOT/'kernel')))
    library = build_library(work/'library', kernel_source=kernel)
    subprocess.run(['clang-18','-O2','-g','-target','bpf','-I'+str(kernel/'tools/include/uapi'),
        '-I'+str(kernel/'tools/lib'),'-I/usr/include/x86_64-linux-gnu',
        ROOT/'runtime/tests/component_object_versions.bpf.c','-c','-o',work/'version.o'],check=True)
    return work/'version.o', library


def test_embedded_map_is_owned_by_complete_object(artifacts):
    path, library = artifacts
    with ComponentVersion(COMPONENT,path,library=library) as version:
        assert version.tables() == [dict(name='rt_component_file_ops',fd=-1)]
        assert len(version.programs()) == 2


def test_explicit_table_entries_keep_programs_without_text_targets(artifacts):
    path, library = artifacts
    table_only = dict(COMPONENT, entry_bindings=[])
    with ComponentVersion(table_only, path, library=library) as version:
        assert len(version.programs()) == 2
        assert version.tables() == [dict(name='rt_component_file_ops', fd=-1)]
        # Table-only and native-text declarations cannot silently overwrite
        # each other's publication contract.
        assert version.lib.rt_component_version_add_target(
            version.handle, b'rt_component_seek', b'rt_component_seek') == -errno.EINVAL
    with ComponentVersion(COMPONENT, path, library=library) as version:
        assert version.lib.rt_component_version_add_target(
            version.handle, b'rt_component_seek', b'rt_component_seek') == 0



def test_explicit_mixed_entries_do_not_turn_table_methods_into_text_targets(artifacts):
    path, library = artifacts
    mixed = dict(COMPONENT, id='mixed', entry_bindings=[
        dict(function='rt_component_ioctl', target='rt_component_ioctl')])
    with ComponentVersion(mixed, path, library=library) as version:
        assert version.lib.rt_component_version_add_target(
            version.handle, b'rt_component_ioctl', None) == -errno.EINVAL
        assert version.lib.rt_component_version_add_target(
            version.handle, b'rt_component_seek', b'rt_component_seek') == -errno.EINVAL
        ComponentEpoch(dict(status='prepared', components=['mixed'],
                            targets=['rt_component_ioctl']), {'mixed': version})
    table_only = dict(COMPONENT, id='methods', entry_bindings=[])
    with ComponentVersion(table_only, path, library=library) as version:
        ComponentEpoch(dict(status='prepared', components=['methods'], targets=[]),
                       {'methods': version})

def test_partial_table_set_and_duplicate_slots_refuse(artifacts):
    path, library = artifacts
    partial = copy.deepcopy(COMPONENT)
    partial['operations_tables'].append(dict(symbol='missing_ops',path=''))
    with pytest.raises(OSError) as missing:
        ComponentVersion(partial,path,library=library)
    assert missing.value.errno == errno.ENOENT
    duplicate = copy.deepcopy(COMPONENT)
    duplicate['bindings'][1]['slot'] = '1'
    with pytest.raises(OSError) as conflict:
        ComponentVersion(duplicate,path,library=library)
    assert conflict.value.errno == errno.EEXIST


def test_uncatalogued_table_refuses_before_kernel_load(artifacts):
    path, library = artifacts
    omitted = copy.deepcopy(COMPONENT)
    omitted['operations_tables'] = []
    with ComponentVersion(omitted,path,library=library) as version:
        with pytest.raises(OSError) as incomplete:
            version.load()
        assert incomplete.value.errno == errno.ENOENT
        assert all(row['fd'] == -1 for row in version.programs())
