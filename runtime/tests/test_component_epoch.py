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


def test_native_epoch_adapters_do_not_add_preconditions(tmp_path):
    root=Path(__file__).resolve().parents[2]
    source=tmp_path/'epoch.c'
    source.write_text(r'''
#include <assert.h>
#include "object_epoch.h"
#include "epoch_capture.h"
static int apply(void *context,unsigned int action) {
 int *value=context;*value+=action==RT_EPOCH_APPLY?10:-10;return 0;
}
int main(void) {
 struct rt_epoch_object object={.version=7};int calls=0;
 assert(rt_epoch_object_migrate(&object,1,2,apply,&calls)==0);
 assert(object.version==2 && calls==10);
 unsigned char frame[64]={0},backup[16]={0};void *targets[2];int payload=17;
 struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,
  .capacity=2,.record_bytes=sizeof(payload)};
 assert(rt_epoch_snapshot_begin(&snapshot,frame,0)==0);
 assert(rt_epoch_snapshot_add(&snapshot,frame,&payload)==0);
 rt_epoch_snapshot_finish(&snapshot,frame);
 *(int *)rt_epoch_records(frame)=32;
 assert(rt_epoch_snapshot_commit(&snapshot,frame,0)==0 && payload==32);
 rt_epoch_snapshot_restore(&snapshot);assert(payload==17);
 assert(rt_epoch_snapshot_enumerate(&snapshot,frame,0)==0);
 assert(rt_epoch_snapshot_enumerate_add(&snapshot,&payload)==0);
 rt_epoch_snapshot_enumerate_finish(&snapshot);
 struct rt_epoch_snapshot *set[]={&snapshot};
 assert(rt_epoch_snapshot_capture_all(set,1)==0);
 payload=45;rt_epoch_snapshot_restore(&snapshot);assert(payload==17);
 return 0;
}
''')
    binary=tmp_path/'epoch'
    subprocess.run(['clang-18','-O2','-I'+str(root/'runtime/link'),source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
