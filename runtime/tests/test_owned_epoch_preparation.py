"""Original-source ownership and complete publication drive epoch preparation."""
import copy
import subprocess

import pytest
from tests.toolchain import build
from runtime.link.components import Components
from runtime.link.component_version import ComponentVersion
from runtime.link.layout_users import owned_publication


def test_component_ownership_groups_original_allocators(tmp_path):
    source=tmp_path/'source.c'
    source.write_text('''struct owned {unsigned a,b;unsigned long long spare;};
extern void *allocate(unsigned long) __attribute__((malloc,alloc_size(1)));
void *make_a(unsigned x){struct owned *p=allocate(sizeof(*p));if(p)p->a=x;return p;}
void *make_b(unsigned x){struct owned *p=allocate(sizeof(*p));if(p)p->b=x;return p;}
''')
    subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    schema=tmp_path/'schema.c';schema.write_text('struct owned {unsigned a,b;unsigned long long spare;};\nint schema(struct owned *p){return p->a;}\n')
    subprocess.run(['clang-18','-O1','-g','-target','bpf','-c',schema,'-o',tmp_path/'schema.o'],check=True)
    tool=build('migrate/owned_components.cpp')
    def component(name,members):return dict(id=name,members=members,owned_types=[],replaceable=True,entry_points=members)
    def analyze(label,components):
        return Components(dict(components=components)).with_owned_types(tmp_path/'source.bc',tmp_path/'schema.o',work=tmp_path/label,tool=tool).catalog
    together=analyze('together',[component('both',['make_a','make_b'])])
    record,=together['components'][0]['owned_types']
    assert record['owners']==['make_a','make_b'] and record['bytes']==16 and len(record['version'])==64
    assert not together['components'][0]['owned_types_complete']
    apart=analyze('apart',[component('a',['make_a']),component('b',['make_b'])])
    assert all(not c['owned_types']for c in apart['components'])
    missing=analyze('missing',[component('a',['make_a'])])
    assert not missing['components'][0]['owned_types']
    private=analyze('private',[component('a',['make_a','make_b']),component('b',['make_a','make_b'])])
    assert all(c['owned_types']==[record]for c in private['components'])
    partial=analyze('partial',[component('a',['make_a','make_b']),component('b',['make_a'])])
    assert all(not c['owned_types']for c in partial['components'])


def test_owned_epoch_requires_running_layout_and_each_population(tmp_path,monkeypatch):
    record=dict(name='state',version='old-layout',bytes=16,owner='allocate',owners=['allocate'],component='a')
    plan=dict(status='prepared',types=['state'],owned_types=[record])
    layout=dict(old_size=16,new_size=16,**{'from':'old-layout','to':'new-layout'})
    population=dict(type='state',layout=layout,conversion_ir='forward.bc',reverse_ir='reverse.bc',max_objects=32,helpers={})
    calls=[]
    def build_group(cls,populations,**options):calls.append((populations,options));return options['out']
    monkeypatch.setattr(ComponentVersion,'build_population_epoch',classmethod(build_group))
    result=ComponentVersion.build_owned_epoch(plan,[population],forward='forward',reverse='reverse',work=tmp_path/'work',out=tmp_path/'out',tool=tmp_path/'linker')
    assert set(result)=={'forward','reverse'} and len(calls)==2
    assert calls[0][0][0]['conversion_ir']=='forward.bc'and not calls[0][1]['reverse']
    assert calls[1][0][0]['conversion_ir']=='reverse.bc'and calls[1][1]['reverse']
    for change,message in [(dict(layout=dict(layout,old_size=8)),'running owned type'),
                           (dict(layout=dict(layout,**{'from':'another-layout'})),'running owned type'),
                           (dict(type='unowned'),'no selected type owner')]:
        with pytest.raises(ValueError,match=message):
            ComponentVersion.build_owned_epoch(plan,[dict(population,**change)],forward='f',reverse='r',work=tmp_path/'bad',out=tmp_path/'bad',tool='unused')
    with pytest.raises(ValueError,match='every changed type'):
        ComponentVersion.build_owned_epoch(plan,[],forward='f',reverse='r',work=tmp_path/'bad',out=tmp_path/'bad',tool='unused')


def test_owned_publication_requires_source_owner(tmp_path):
    # Use the real compiler/source/native-unit join, including its inline and
    # folded users, rather than inventing a second publication planner.
    from runtime.tests.test_layout_users import prepare_users
    plugin=build('migrate/layout_users.cpp',plugin=True);reader=build('component_link/link_units.cpp')
    facts,inventory,catalog,plain=prepare_users(tmp_path,plugin,reader)
    with pytest.raises(ValueError,match='original-source owner'):
        owned_publication(catalog,facts,inventory,['rt_layout'])
    # Ownership collection is exercised above and by the live heap KVM case.
    # This isolates its use by the existing source-user planner.
    owner=next(c for c in catalog['components']if'rt_users_add'in c['members'])
    owner['owned_types']=[dict(name='rt_layout',version='layout',bytes=16,owner='rt_users_add',owners=['rt_users_add'])]
    plan=owned_publication(catalog,facts,inventory,['rt_layout'])
    assert owned_publication(catalog,facts,inventory)==plan
    assert plan['targets']==plain['targets']and plan['owned_types'][0]['component']==owner['id']
    duplicate=copy.deepcopy(catalog)
    next(c for c in duplicate['components']if c['id']!=owner['id'])['owned_types']=owner['owned_types']
    with pytest.raises(ValueError,match='ambiguous original-source owner'):
        owned_publication(duplicate,facts,inventory,['rt_layout'])
