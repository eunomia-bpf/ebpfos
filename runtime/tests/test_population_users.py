"""Opaque lifetime functions join the same complete source publication."""
import copy
import json
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import build
from runtime.link.layout_users import discover, publication

ROOT=Path(__file__).resolve().parents[2]


def test_opaque_lifetime_inline_holder_joins_epoch(tmp_path):
    source=tmp_path/'source.c'
    source.write_text('''struct state {unsigned a,b;};struct state value;
#define ENTRY __attribute__((noinline,patchable_function_entry(5,0)))
extern void release(void *);
ENTRY unsigned long read_value(unsigned long x){return value.a+x;}
static __attribute__((always_inline)) inline unsigned long discard(unsigned long x){release((void *)x);return x;}
ENTRY unsigned long remove_value(unsigned long x){return discard(x);}
static const void *const entries[]={read_value,remove_value};
const void *const *const ebpfos_native_entry_functions=entries;
const unsigned ebpfos_native_entry_function_count=2;
static const unsigned char offsets[]={0,0};const unsigned char *const ebpfos_native_entry_offsets=offsets;
''')
    host=tmp_path/'host.c';host.write_text('void release(void *p){(void)p;}int main(void){return 0;}\n')
    subprocess.run(['clang-18','-O2','-g','-fno-pie','-no-pie',source,host,'-o',tmp_path/'native'],check=True)
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    plugin=build('migrate/layout_users.cpp',plugin=True);reader=build('component_link/link_units.cpp')
    facts=discover(source,[],['state'],plugin=plugin,out=tmp_path/'users.json')
    inventory=json.loads(subprocess.check_output([reader,tmp_path/'source.bc',tmp_path/'native']))
    catalog=json.loads(subprocess.check_output([reader,tmp_path/'source.bc',tmp_path/'native','--components']))
    plain=publication(catalog,[facts],inventory,['state'])
    assert plain['targets']==['read_value']
    lifetime={'state':['discard']}
    plan=publication(catalog,[facts],inventory,['state'],population_users=lifetime)
    assert plan['targets']==['read_value','remove_value']
    assert plan['population_users']==lifetime and len(plan['components'])==2
    # The function's source type is erased, but its inline holder remains a
    # complete native replacement obligation, never a name added after planning.
    missing=copy.deepcopy(inventory)
    missing['functions']=[f for f in missing['functions']if f['source_name']!='discard']
    with pytest.raises(ValueError,match='source user unit refused'):
        publication(catalog,[facts],missing,['state'],population_users=lifetime)
    blocked=copy.deepcopy(catalog)
    next(c for c in blocked['components']if'remove_value'in c['entry_points'])['replaceable']=False
    with pytest.raises(ValueError,match='not replaceable'):
        publication(blocked,[facts],inventory,['state'],population_users=lifetime)
    with pytest.raises(ValueError,match='unselected type'):
        publication(catalog,[facts],inventory,['state'],population_users={'other':['discard']})
    with pytest.raises(ValueError,match='source function names'):
        publication(catalog,[facts],inventory,['state'],population_users={'state':'discard'})
    for name,data in [('catalog',catalog),('inventory',inventory),('lifetime',lifetime)]:
        (tmp_path/(name+'.json')).write_text(json.dumps(data))
    result=subprocess.run(['python3',ROOT/'tools/rt.py','components','plan-epoch',
        '--catalog',tmp_path/'catalog.json','--inventory',tmp_path/'inventory.json',
        '--source-users',tmp_path/'users.json','--type','state','--population-users',tmp_path/'lifetime.json',
        '--out',tmp_path/'plan.json'],check=True,capture_output=True,text=True)
    assert json.loads(result.stdout)['targets']==plan['targets']
    assert json.loads((tmp_path/'plan.json').read_text())['population_users']==lifetime
