"""A private source allocator keeps its facts in every component object."""
import copy
import json
import subprocess

import pytest
from tests.toolchain import build
from runtime.link.components import Components
from runtime.link.layout_users import discover, owned_publication


def test_shared_private_allocator_prepares_one_owned_type(tmp_path):
    source=tmp_path/'source.c'
    source.write_text('''struct state {unsigned a,b;unsigned long long spare;};
extern void *allocate(unsigned long) __attribute__((__malloc__,alloc_size(1)));
extern unsigned long insert(void *);
static __attribute__((__noinline__)) struct state *make(unsigned x)
{struct state *p=allocate(sizeof(*p));if(p){p->a=x;p->b=7;}return p;}
#define ENTRY __attribute__((__noinline__,patchable_function_entry(5,0)))
ENTRY unsigned long create_a(unsigned x){return insert(make(x));}
ENTRY unsigned long create_b(unsigned x){return insert(make(x));}
static const void *const entries[]={create_a,create_b};
const void *const *const ebpfos_native_entry_functions=entries;
const unsigned ebpfos_native_entry_function_count=2;
static const unsigned char offsets[2]={};const unsigned char *const ebpfos_native_entry_offsets=offsets;
''')
    host=tmp_path/'host.c';host.write_text('#include <stdlib.h>\nvoid *allocate(unsigned long n){return malloc(n);}\nunsigned long insert(void *p){return (unsigned long)p;}\nint main(void){return 0;}\n')
    subprocess.run(['clang-18','-O1','-g','-fno-pie','-no-pie',source,host,'-o',tmp_path/'native'],check=True)
    subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    schema=tmp_path/'schema.c';schema.write_text('struct state {unsigned a,b;unsigned long long spare;};\nunsigned schema(struct state *p){return p->a;}\n')
    subprocess.run(['clang-18','-O1','-g','-target','bpf','-c',schema,'-o',tmp_path/'schema.o'],check=True)
    reader=build('component_link/link_units.cpp');owner=build('migrate/owned_components.cpp');plugin=build('migrate/layout_users.cpp',plugin=True)
    inventory=json.loads(subprocess.check_output([reader,tmp_path/'source.bc',tmp_path/'native']))
    catalog=Components(json.loads(subprocess.check_output([reader,tmp_path/'source.bc',tmp_path/'native','--components'])))
    catalog=catalog.with_owned_types(tmp_path/'source.bc',tmp_path/'schema.o',work=tmp_path/'ownership',tool=owner).catalog
    facts=[discover(source,[],['state'],plugin=plugin,out=tmp_path/'users.json')]
    plan=owned_publication(catalog,facts,inventory,['state'])
    record,=plan['owned_types']
    assert record['owners']==['make']and record['components']==['function:create_a','function:create_b']
    assert record['bytes']==16 and len(record['version'])==64
    assert plan['targets']==['create_a','create_b']and plan['components']==record['components']
    assert all(c['private_members']==['make']and not c['owned_types_complete']for c in catalog['components'])
    for missing in [False,True]:
        bad=copy.deepcopy(catalog)
        if missing:bad['components'][0]['owned_types']=[]
        else:bad['components'][0]['owned_types'][0]['version']='another-layout'
        with pytest.raises(ValueError,match='ambiguous original-source owner'):
            owned_publication(bad,facts,inventory,['state'])
