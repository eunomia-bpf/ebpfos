"""Ordered layout preparation keeps migration and old-layout offsets exclusive."""
import ctypes
import json
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import build
from runtime.link.component_version import ComponentVersion


def tools(tmp_path):
    folder=tmp_path/'tools';folder.mkdir()
    for name,source in [('layout-types','layout_types.cpp'),('core-fields','core_fields.cpp'),('side-fields','side_fields.cpp')]:
        (folder/name).symlink_to(build('migrate/'+source))
    return folder


def source(tmp_path,label,body,target='bpf'):
    path=tmp_path/(label+'.c');path.write_text(body)
    out=path.with_suffix('.bc')
    subprocess.run(['clang-18','-target',target,'-O1','-g','-fPIC','-emit-llvm','-c',path,'-o',out],check=True)
    return out


def test_added_fields_precede_epoch_and_keep_native_state(tmp_path):
    before='struct state {unsigned value;unsigned long count;};struct state state={3,7};\n'
    after='struct state {unsigned long extra,count;unsigned value;};struct state state={11,999,999};\n'
    old=source(tmp_path,'old',before)
    new=source(tmp_path,'new',after+'unsigned long update(unsigned long x){state.value+=x;state.count+=x;state.extra+=2*x;return state.value+state.count+state.extra;}')
    result=ComponentVersion.prepare_layout_update([dict(component=dict(id='update'),original_ir=old,new_ir=new,types={'state':'state'})],work=tmp_path/'work',tools=tools(tmp_path))
    assert result['strategy']=='fields'and 'callbacks'not in result
    assert [a['stage']for a in result['attempts']]==['core-fields','side-fields']
    ir=Path(result['versions'][0]['ir'])
    assert result['versions'][0]['types'][0]['strategy']=='side'
    subprocess.run(['clang-18','-shared','-fPIC',tmp_path/'old.c',ir,'-o',tmp_path/'check.so'],check=True)
    library=ctypes.CDLL(str(tmp_path/'check.so'))
    library.update.argtypes=[ctypes.c_ulong];library.update.restype=ctypes.c_ulong
    assert library.update(5)==8+12+21
    assert library.update(2)==10+14+25


def test_same_offset_representation_cannot_be_an_empty_relocation(tmp_path):
    old=source(tmp_path,'old','struct state {unsigned a,pad;};struct state s;unsigned read(void){return s.a;}')
    new=source(tmp_path,'new','struct state {unsigned long a;};struct state s;unsigned long read(void){return s.a;}')
    with pytest.raises(ValueError,match='owned migration epoch'):
        ComponentVersion.prepare_layout_update([dict(component=dict(id='read'),original_ir=old,new_ir=new,types={'state':'state'})],work=tmp_path/'work',tools=tools(tmp_path))
    result=json.loads((tmp_path/'work/layout-update.json').read_text())
    assert result['status']=='refused'and result['versions'][0]['types'][0]['strategy']=='epoch'
    assert all(a['report']['status']=='inapplicable'for a in result['attempts'])


def test_epoch_discards_all_old_layout_relocations(tmp_path,monkeypatch):
    old=source(tmp_path,'old','struct state {unsigned a,pad;};struct other {unsigned a,b;};struct state s;struct other o;unsigned read(void){return s.a+o.a+o.b;}')
    new=source(tmp_path,'new','struct state {unsigned long a;};struct other {unsigned b,a;};struct state s;struct other o;unsigned long read(void){return s.a+o.a+o.b;}','bpf')
    # Both compiler inputs must use one target ABI. CO-RE's standard lowering
    # is available only for BPF, so compile the original with the same target.
    old=source(tmp_path,'old',(tmp_path/'old.c').read_text(),'bpf')
    versions=[dict(component=dict(id='changed'),original_ir=old,new_ir=new,types={'state':'state'}),
              dict(component=dict(id='moved'),original_ir=old,new_ir=new,types={'other':'other'})]
    prepared=tools(tmp_path)
    for label in ['old','new']:
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',tmp_path/(label+'.c'),'-o',tmp_path/(label+'.o')],check=True)
    subprocess.run([prepared/'layout-types',old,new,tmp_path/'types.json','state=state','other=other',
                    '--btf',tmp_path/'old.o',tmp_path/'new.o'],check=True)
    types={t['type']:t for t in json.loads((tmp_path/'types.json').read_text())['types']}
    for v in versions:v.update(old_btf=tmp_path/'old.o',new_btf=tmp_path/'new.o')
    owned=[dict(name=n,version=types[n]['old_version'],bytes=8)for n in ['state','other']]
    plan=dict(status='prepared',types=['other','state'],components=['changed','moved'],owned_types=owned)
    populations=[dict(type=n,layout=dict(old_type=n,new_type=n,old_size=8,new_size=8,**{'from':types[n]['old_version'],'to':types[n]['new_version']}),
                      conversion_ir='forward.bc',reverse_ir='reverse.bc',max_objects=2,helpers={})for n in ['state','other']]
    epoch=dict(plan=plan,populations=populations,forward='forward',reverse='reverse')
    calls=[]
    def group(cls,populations,**options):calls.append((populations,options));return options['out']
    monkeypatch.setattr(ComponentVersion,'build_population_epoch',classmethod(group))
    result=ComponentVersion.prepare_layout_update(versions,work=tmp_path/'work',tools=prepared,epoch=epoch,migration_tool='unused')
    assert result['strategy']=='epoch'and len(calls)==2
    assert all(v['ir']==str(new)for v in result['versions'])
    assert any(a['report'].get('relocations')for a in result['attempts']if a['component']=='moved')
    for change,message in [(dict(plan=dict(plan,components=['changed'])),'every publication component'),
                           (dict(plan=dict(plan,types=['state'])),'exactly the requested'),
                           (dict(populations=[dict(populations[0],layout=dict(populations[0]['layout'],**{'to':'another-layout'}))]),'requested source layouts'),
                           (dict(populations=[dict(populations[0],layout=dict(populations[0]['layout'],new_type='other'))]),'requested source layouts'),
                           (dict(populations=[populations[0]]),'every changed type')]:
        calls.clear()
        with pytest.raises(ValueError,match=message):
            ComponentVersion.prepare_layout_update(versions,work=tmp_path/('bad-'+str(len(message))),tools=prepared,
                epoch=dict(epoch,**change),migration_tool='unused')
        assert not calls
    # Equal names and allocation sizes do not excuse a mismatched source BTF.
    versions[0]['new_btf']=tmp_path/'old.o'
    with pytest.raises(subprocess.CalledProcessError):
        ComponentVersion.prepare_layout_update(versions,work=tmp_path/'bad-btf',tools=prepared,
            epoch=epoch,migration_tool='unused')
    assert not calls


def test_compiler_failure_does_not_become_epoch_admission(tmp_path):
    prepared=tools(tmp_path)
    old=source(tmp_path,'old','struct state {unsigned a,b;};struct state s;unsigned read(void){return s.a+s.b;}','bpf')
    new=source(tmp_path,'new','struct state {unsigned b,a;};struct state s;unsigned read(void){return s.a+s.b;}','bpf')
    # Model a crashed compiler, not a structured unsupported-layout verdict.
    (prepared/'core-fields').unlink();broken=prepared/'core-fields'
    broken.write_text('#!/bin/sh\nexit 1\n');broken.chmod(0o755)
    with pytest.raises(subprocess.CalledProcessError):
        ComponentVersion.prepare_layout_update([dict(component=dict(id='read'),original_ir=old,new_ir=new,types={'state':'state'})],work=tmp_path/'work',tools=prepared)
