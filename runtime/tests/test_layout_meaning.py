"""Unchanged BTF layouts do not discharge a declared meaning conversion."""
import ctypes as C
import json
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import build
from runtime.link.component_version import ComponentVersion
from runtime.tests.test_layout_update import tools


def meaning_policy(work):
    header=Path(__file__).with_name('enum_epoch_types.h')
    text='#define RT_ENUM_MEANING\n#include "'+str(header)+'"\nstruct v_enum_state state;\n'
    source=work/'schema.c';source.write_text(text)
    types=work/'schema.o'
    subprocess.run(['clang-18','-target','bpf','-g','-O1','-c',source,'-o',types],check=True)
    ir=work/'schema.bc'
    subprocess.run(['clang-18','-target','bpf','-g','-O1','-emit-llvm','-c',source,'-o',ir],check=True)
    pairs='V_STATUS_IDLE:V_STATUS_BUSY,V_STATUS_READY:V_STATUS_IDLE,V_STATUS_BUSY:V_STATUS_READY'
    command=[build('migrate/version_pass.cpp'),'--old-btf',types,'--new-btf',types,
        '--old-type','v_enum_state','--new-type','v_enum_state','--elf',types,'--out',work/'layout.h',
        '--llvm-out',work/'forward.bc','--reverse-llvm-out',work/'reverse.bc','--field-enum','status='+pairs]
    result=subprocess.run(command,check=True,capture_output=True,text=True)
    layout=json.loads(result.stdout);(work/'layout.json').write_text(result.stdout)
    assert layout['from']==layout['to']and layout['old_size']==layout['new_size']==16
    plan=dict(status='prepared',types=['v_enum_state'],components=['state'],owned_types=[
        dict(name='v_enum_state',version=layout['from'],bytes=16,owner='source_owner')])
    population=dict(type='v_enum_state',layout=layout,conversion_ir=work/'forward.bc',reverse_ir=work/'reverse.bc',
        max_objects=6,helpers=dict(prepare='prepare',commit='commit',restore='restore'))
    epoch=dict(plan=plan,populations=[population],forward='forward',reverse='reverse',meaning_changes=['v_enum_state'])
    version=dict(component=dict(id='state'),original_ir=ir,new_ir=ir,old_btf=types,new_btf=types)
    return version,epoch


def test_meaning_epoch_uses_current_values_without_layout_change(tmp_path,monkeypatch):
    version,epoch=meaning_policy(tmp_path);calls=[]
    def group(cls,populations,**options):calls.append((populations,options));return options['out']
    monkeypatch.setattr(ComponentVersion,'build_population_epoch',classmethod(group))
    prepared=tools(tmp_path)
    result=ComponentVersion.prepare_layout_update([version],work=tmp_path/'prepared',tools=prepared,epoch=epoch,migration_tool='unused')
    assert result['strategy']=='epoch'and len(calls)==2
    record,=result['versions'][0]['types']
    assert record['strategy']=='epoch'and record['layout_strategy']=='unchanged'
    assert record['old_version']==record['new_version']
    assert result['versions'][0]['ir']==str(version['new_ir'])
    assert all(a['report']['status']=='inapplicable'for a in result['attempts'])
    # The conversion itself is real BTF-generated machine code, not the builder substitute.
    functions=[]
    for name,symbol in [('forward','gm_migrate_generated'),('reverse','gm_migrate_reverse_generated')]:
        subprocess.run(['clang-18','-shared','-fPIC',tmp_path/(name+'.bc'),'-o',tmp_path/(name+'.so')],check=True)
        call=getattr(C.CDLL(str(tmp_path/(name+'.so'))),symbol)
        call.argtypes=[C.c_void_p,C.c_ulong,C.c_void_p,C.c_ulong];call.restype=C.c_int;functions.append(call)
    for old,new in [(-1,23),(7,-1),(23,7)]:
        a=C.create_string_buffer(16);b=C.create_string_buffer(16);c=C.create_string_buffer(16)
        C.c_int32.from_buffer(a).value=old;C.c_uint32.from_buffer(a,4).value=31
        assert functions[0](a,16,b,16)==0
        assert C.c_int32.from_buffer(b).value==new
        C.c_uint32.from_buffer(b,4).value=43
        assert functions[1](b,16,c,16)==0
        assert C.c_int32.from_buffer(c).value==old and C.c_uint32.from_buffer(c,4).value==43
    # Missing source selection and absent populations must not disappear.
    calls.clear()
    for change,message in [(dict(meaning_changes=['missing']),'meaning change'),
                           (dict(meaning_changes=['v_enum_state','v_enum_state']),'meaning changes'),
                           (dict(meaning_changes='v_enum_state'),'meaning changes'),
                           (dict(populations=[]),'meaning change')]:
        with pytest.raises(ValueError,match=message):
            ComponentVersion.prepare_layout_update([version],work=tmp_path/('bad-'+str(len(message))),
                tools=prepared,epoch=dict(epoch,**change),migration_tool='unused')
        assert not calls
    selected=dict(version,types={})
    with pytest.raises(ValueError,match='meaning change'):
        ComponentVersion.prepare_layout_update([selected],work=tmp_path/'unselected',tools=prepared,epoch=epoch,migration_tool='unused')
    # Merely supplying an unused epoch must not force conversion by default.
    ordinary=dict(epoch,meaning_changes=[])
    result=ComponentVersion.prepare_layout_update([version],work=tmp_path/'ordinary',tools=prepared,epoch=ordinary,migration_tool='unused')
    assert result['strategy']=='fields'and not calls
