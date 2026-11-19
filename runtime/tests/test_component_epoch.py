"""Real ELF/library compatibility; live migration is covered in KVM."""
import errno
import subprocess
from pathlib import Path

import pytest
from runtime.link.component_version import ComponentVersion
from tools.kvm_guest import case_option


@pytest.fixture
def prepared(request):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:pytest.skip('add prepared libraries and objects to --guest-config for this test')
    return Path(supplied)


def component():
    return dict(members=['v_epoch_sum','v_epoch_add'],
                entry_points=['v_epoch_add','v_epoch_sum'])


def callbacks():
    return dict(members=['v_epoch_forward','v_epoch_reverse'],
                entry_points=['v_epoch_forward','v_epoch_reverse'])


@pytest.mark.parametrize('name',['libcomponent.so','old-libcomponent.so'])
def test_existing_native_objects_and_member_lookup(prepared,name):
    with ComponentVersion(component(),prepared/'first.o',library=prepared/name)as version:
        assert {p['member'] for p in version.programs()}==set(component()['members'])
        assert version.program_fd('v_epoch_sum')==-1
        with pytest.raises(OSError) as internal:version.program_fd('v_epoch_forward')
        assert internal.value.errno==errno.ENOENT
        with pytest.raises(OSError)as failure:version.program_fd('missing')
        assert failure.value.errno==errno.ENOENT
    with ComponentVersion(callbacks(),prepared/'callbacks-first.o',library=prepared/name) as version:
        assert version.program_fd('v_epoch_forward')==-1
        assert len(version.programs())==2


def test_old_library_explicit_epoch_refusal(prepared):
    with ComponentVersion(component(),prepared/'first.o',library=prepared/'old-libcomponent.so')as version:
        with pytest.raises(OSError)as failure:version.link(module='owned_epoch_fixture',epoch=True)
        assert failure.value.errno==errno.EOPNOTSUPP


def test_unsupported_scope_keeps_epoch_request(prepared):
    with ComponentVersion(component(),prepared/'first.o',library=prepared/'libcomponent.so')as version:
        for scope in ['cgroup','object']:
            with pytest.raises(OSError)as failure:version.bind(scope=scope,epoch=True,cgroup='/unused')
            assert failure.value.errno==errno.EOPNOTSUPP


def test_callback_component_requires_its_version_pin():
    root=Path(__file__).resolve().parents[2]
    result=subprocess.run(['python3',root/'tools/rt.py','components','update',
        '--catalog','/unused','--component','code','--version-pin','/unused',
        '--link-pin','/unused','--migration-component','callbacks'],capture_output=True,text=True)
    assert result.returncode==2
    assert '--migration-component requires --migration-version-pin' in result.stderr
