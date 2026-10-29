"""Source users and inline copies form a complete component publication."""
import copy
import ctypes as C
import json
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import build
from runtime.link.layout_users import discover, publication
from runtime.link.component_version import ComponentEpoch

ROOT=Path(__file__).resolve().parents[2]


def prepare_users(work,plugin,reader):
    source=ROOT/'runtime/tests/type_user_functions.c'
    offset=ROOT/'runtime/tests/type_user_offset.c'
    subprocess.run(['clang-18','-g','-O2','-fno-pie','-no-pie',source,
        offset,ROOT/'runtime/tests/type_user_host.c','-o',work/'native'],check=True)
    facts=[]
    for number,path in enumerate([source,offset]):
        subprocess.run(['clang-18','-g','-O2','-emit-llvm','-c',path,'-o',work/(str(number)+'.bc')],check=True)
        facts.append(discover(path,[],['rt_layout'],plugin=plugin,out=work/('users'+str(number)+'.json')))
    subprocess.run(['llvm-link-18',work/'0.bc',work/'1.bc','-o',work/'source.bc'],check=True)
    inventory=json.loads(subprocess.check_output([reader,work/'source.bc',work/'native']))
    catalog=json.loads(subprocess.check_output([reader,work/'source.bc',work/'native','--components']))
    plan=publication(catalog,facts,inventory,['rt_layout'])
    return facts,inventory,catalog,plan


def test_source_users_close_inline_and_folded_layouts(tmp_path):
    plugin=build('migrate/layout_users.cpp',plugin=True)
    reader=build('component_link/link_units.cpp')
    facts,inventory,catalog,plan=prepare_users(tmp_path,plugin,reader)
    assert {u['name']for fact in facts for u in fact['records'][0]['users']}=={'layout_sum','rt_users_read','rt_users_add','rt_users_offset'}
    assert plan['targets']==['rt_users_add','rt_users_offset','rt_users_read']
    assert len(plan['components'])==3
    inline=next(row for row in inventory['functions']if row['source_name']=='layout_sum')
    assert inline['native_copies']==['rt_users_read']and not inline['native_definitions']
    missing=copy.deepcopy(inventory)
    missing['functions']=[r for r in missing['functions']if r['source_name']!='rt_users_offset']
    with pytest.raises(ValueError,match='missing final source user'):
        publication(catalog,facts,missing,['rt_layout'])
    blocked=copy.deepcopy(catalog)
    next(c for c in blocked['components']if'rt_users_offset'in c['entry_points'])['replaceable']=False
    with pytest.raises(ValueError,match='not replaceable'):
        publication(blocked,facts,inventory,['rt_layout'])
    bad=copy.deepcopy(facts);bad[0]['assembly_complete']=False
    with pytest.raises(ValueError,match='assembly'):
        publication(catalog,bad,inventory,['rt_layout'])
    class Lib:_handle=1
    class Version:
        lib=Lib()
        def __init__(self,component):self.component=component
        def _open(self):return C.c_void_p(7)
    selected={c['id']:Version(c)for c in catalog['components']if c['id']in plan['components']}
    ComponentEpoch(plan,selected)
    with pytest.raises(ValueError,match='every layout-user component'):
        ComponentEpoch(plan,dict(list(selected.items())[:-1]))


def test_users_include_containers_casts_and_non_function_constants(tmp_path):
    plugin=build('migrate/layout_users.cpp',plugin=True)
    source=tmp_path/'input.c'
    source.write_text('struct state {unsigned a,b;};struct outer {struct state *item;};\n'
        'unsigned read(struct outer *p){return p->item->a;}\n'
        'unsigned cast(void *p){return ((struct state *)p)->b;}\n'
        'unsigned size(void){return sizeof(struct state);}\n'
        'unsigned offset(void){return __builtin_offsetof(struct state,b);}\n'
        'static unsigned outside=__builtin_offsetof(struct state,b);\n')
    facts=discover(source,[],['state'],plugin=plugin,out=tmp_path/'users.json')
    record=facts['records'][0]
    assert {u['name']for u in record['users']}=={'read','cast','size','offset'}
    assert record['non_function_layout_use']
