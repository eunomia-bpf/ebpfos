"""Real ELF/library compatibility; live migration is covered in KVM."""
import errno
import os
from pathlib import Path

import pytest
from runtime.link.component_version import ComponentVersion


@pytest.fixture
def prepared():
    supplied=os.environ.get('RT_COMPONENT_EPOCH_INPUTS')
    if not supplied:pytest.skip('set RT_COMPONENT_EPOCH_INPUTS to prepared libraries and objects')
    return Path(supplied)


def component():
    return dict(members=['v_epoch_sum','v_epoch_add','v_epoch_forward','v_epoch_reverse'],
                entry_points=['v_epoch_add','v_epoch_sum'])


@pytest.mark.parametrize('name',['libcomponent.so','old-libcomponent.so'])
def test_existing_native_objects_and_member_lookup(prepared,name):
    with ComponentVersion(component(),prepared/'first.o',library=prepared/name)as version:
        assert {p['member'] for p in version.programs()}==set(component()['members'])
        assert version.program_fd('v_epoch_forward')==-1
        with pytest.raises(OSError)as failure:version.program_fd('missing')
        assert failure.value.errno==errno.ENOENT


def test_old_library_explicit_epoch_refusal(prepared):
    with ComponentVersion(component(),prepared/'first.o',library=prepared/'old-libcomponent.so')as version:
        with pytest.raises(OSError)as failure:version.link(module='owned_epoch_fixture',epoch=True)
        assert failure.value.errno==errno.EOPNOTSUPP


def test_unsupported_scope_keeps_epoch_request(prepared):
    with ComponentVersion(component(),prepared/'first.o',library=prepared/'libcomponent.so')as version:
        for scope in ['cgroup','object']:
            with pytest.raises(OSError)as failure:version.bind(scope=scope,epoch=True,cgroup='/unused')
            assert failure.value.errno==errno.EOPNOTSUPP
