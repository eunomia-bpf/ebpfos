"""Real ELF/skeleton controls; kernel execution is in the KVM companion."""
import errno
import os
from pathlib import Path
import subprocess

import pytest

from runtime.link.component_version import ComponentVersion, build_library

ROOT = Path(__file__).resolve().parents[2]
KERNEL = Path(os.environ.get('RT_COMPONENT_SDK', str(ROOT/'kernel')))
COMPONENT = dict(id='operations:test', members=['rt_component_a', 'rt_component_b'],
                 entry_points=['rt_component_a', 'rt_component_b'])


@pytest.fixture(scope='module')
def artifacts(tmp_path_factory):
    work = tmp_path_factory.mktemp('component-objects')
    library = build_library(work/'library', kernel_source=KERNEL)
    for name, flags in [('same', []), ('missing', ['-DMISSING_MEMBER']),
                        ('second', ['-DREVERSE_ROOTS', '-DROOT_A=second_a', '-DROOT_B=second_b'])]:
        subprocess.run(['clang-18', '-O2', '-g', '-fno-strict-overflow', '-target', 'bpf',
                        '-I'+str(KERNEL/'tools/include/uapi'), '-I'+str(KERNEL/'tools/lib'),
                        '-I/usr/include/x86_64-linux-gnu', *flags,
                        ROOT/'runtime/tests/component_versions.bpf.c', '-c', '-o', work/(name+'.o')], check=True)
    return work, library


def test_open_is_read_only_and_root_names_do_not_define_members(artifacts):
    work, library = artifacts
    for name in ['same', 'second']:
        with ComponentVersion(COMPONENT, work/(name+'.o'), library=library) as version:
            assert version.programs() == [dict(member='rt_component_a', fd=-1),
                                          dict(member='rt_component_b', fd=-1)]
            assert version.libbpf_version
        with pytest.raises(ValueError, match='closed'):
            version.programs()


def test_incomplete_and_extra_programs_refuse_before_load(artifacts):
    work, library = artifacts
    with pytest.raises(OSError) as missing:
        ComponentVersion(COMPONENT, work/'missing.o', library=library)
    assert missing.value.errno == errno.ENOENT
    partial = dict(id='partial', members=['rt_component_a'], entry_points=['rt_component_a'])
    with pytest.raises(OSError) as extra:
        ComponentVersion(partial, work/'same.o', library=library)
    assert extra.value.errno == errno.E2BIG


def test_unsupported_scope_never_falls_back_to_global(artifacts):
    work, library = artifacts
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        for scope in ['object']:
            with pytest.raises(OSError) as failure:
                version.bind(scope=scope)
            assert failure.value.errno == errno.EOPNOTSUPP
        with pytest.raises(ValueError, match='cgroup path'):
            version.bind(scope='cgroup')
        with pytest.raises(ValueError, match='requires cgroup scope'):
            version.bind(cgroup='/sys/fs/cgroup')
        assert all(row['fd'] == -1 for row in version.programs())


def test_rebuilding_library_preserves_open_object_mapping(artifacts):
    work, library = artifacts
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        inode = library.stat().st_ino
        build_library(library.parent, kernel_source=KERNEL)
        assert library.stat().st_ino != inode
        assert len(version.programs()) == 2


def test_pin_failure_removes_only_the_new_directory(artifacts, tmp_path):
    work, library = artifacts
    existing = tmp_path/'existing'
    existing.mkdir()
    marker = existing/'keep'
    marker.write_text('owned by caller')
    with ComponentVersion(COMPONENT, work/'same.o', library=library) as version:
        with pytest.raises(OSError) as failure:
            version.pin(existing)
        assert failure.value.errno == errno.EEXIST
        assert marker.read_text() == 'owned by caller'
        new = tmp_path/'new'
        with pytest.raises(OSError):
            version.pin(new)
        assert not new.exists()
