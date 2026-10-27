"""Actual ELF descriptor parsing; resident execution is checked in KVM."""
import errno
import os
from pathlib import Path
import subprocess
import pytest
from runtime.link.component_version import ComponentVersion, build_library

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = dict(members=['rt_component_a','rt_component_b'],
                 entry_points=['rt_component_a','rt_component_b'])


@pytest.fixture(scope='module')
def artifacts(tmp_path_factory):
    work = tmp_path_factory.mktemp('component-native')
    kernel = Path(os.environ.get('RT_COMPONENT_SDK', str(ROOT/'kernel')))
    library = build_library(work/'library', kernel_source=kernel)
    for label, flags in [('native',[]),('mixed',['-DMIXED']),('bad',['-DBAD_DESCRIPTOR']),
                         ('missing',['-DMISSING_MEMBER']),('duplicate',['-DDUPLICATE_MEMBER'])]:
        subprocess.run(['clang-18','-O2','-g','-target','bpf','-I'+str(kernel/'tools/include/uapi'),
            '-I'+str(kernel/'tools/lib'),'-I/usr/include/x86_64-linux-gnu',*flags,
            ROOT/'runtime/tests/component_native_versions.bpf.c','-c','-o',work/(label+'.o')],check=True)
    return work,library


def test_native_and_mixed_are_complete_unloaded_objects(artifacts):
    work,library = artifacts
    for label in ['native','mixed']:
        with ComponentVersion(COMPONENT,work/(label+'.o'),library=library) as version:
            assert version.programs() == [dict(member='rt_component_a',fd=-1),dict(member='rt_component_b',fd=-1)]


def test_malformed_native_descriptor_refuses_before_load(artifacts):
    work,library = artifacts
    with pytest.raises(OSError) as failure:
        ComponentVersion(COMPONENT,work/'bad.o',library=library)
    assert failure.value.errno == errno.EINVAL


def test_native_member_completeness_and_uniqueness(artifacts):
    work,library = artifacts
    for label,code in [('missing',errno.ENOENT),('duplicate',errno.EEXIST)]:
        with pytest.raises(OSError) as failure:
            ComponentVersion(COMPONENT,work/(label+'.o'),library=library)
        assert failure.value.errno == code
