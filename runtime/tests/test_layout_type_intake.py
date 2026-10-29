"""Infer retained named layout changes from source IR and matching BTF."""
import ctypes as C
import json
from pathlib import Path
import subprocess

import pytest
from runtime.link.component_version import ComponentVersion
from runtime.tests.test_layout_update import source,tools
from tests.toolchain import build


def btf(work,name,ir):
    out=work/(name+'.o')
    subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',ir,'-o',out],check=True)
    return out


def test_discover_all_named_changes_and_keep_pointer_holders_separate(tmp_path):
    common='struct stable {unsigned value;};struct stable stable;'
    old=source(tmp_path,'old',common+'''
struct state {unsigned value,pad;};struct state state;
struct holder {struct state *object;};struct holder holder;
struct extra {unsigned a,b;};struct extra extra;
unsigned read(void){return state.value+extra.a+extra.b;}
''')
    new=source(tmp_path,'new',common+'''
struct state {unsigned long value;};struct state state;
struct holder {struct state *object;};struct holder holder;
struct extra {unsigned b,a;};struct extra extra;
unsigned long read(void){return state.value+extra.a+extra.b;}
''')
    before=btf(tmp_path,'old',old);after=btf(tmp_path,'new',new);tool=build('migrate/layout_types.cpp')
    command=[tool,old,new,tmp_path/'report.json','--discover','--btf',before,after]
    subprocess.run(command,check=True)
    result=json.loads((tmp_path/'report.json').read_text());assert result['discovered']
    rows={row['type']:row for row in result['types']}
    assert set(rows)=={'state','extra'}
    assert rows['state']['strategy']=='epoch' and rows['extra']['strategy']=='core'
    assert all(row['old_version']!=row['new_version']for row in rows.values())
    # An incomplete Native/source pairing cannot establish the discovered change.
    result=subprocess.run([*command[:-2],before,before],capture_output=True,text=True)
    assert result.returncode and 'BTF differs'in result.stderr
    result=subprocess.run([tool,old,new,tmp_path/'no-btf.json','--discover'],capture_output=True,text=True)
    assert result.returncode and 'requires old and new'in result.stderr


def test_automatic_side_preparation_keeps_live_native_values(tmp_path):
    old=source(tmp_path,'old','struct state {unsigned value;unsigned long count;};struct state state={3,7};')
    new=source(tmp_path,'new','''struct state {unsigned long extra,count;unsigned value;};struct state state={11,999,999};
unsigned long update(unsigned long x){state.value+=x;state.count+=x;state.extra+=2*x;return state.value+state.count+state.extra;}
''')
    original_btf=btf(tmp_path,'old',old);new_btf=btf(tmp_path,'new',new)
    version=dict(component=dict(id='update'),original_ir=old,new_ir=new,old_btf=original_btf,new_btf=new_btf)
    result=ComponentVersion.prepare_layout_update([version],work=tmp_path/'work',tools=tools(tmp_path))
    assert result['strategy']=='fields' and result['versions'][0]['types'][0]['type']=='state'
    assert result['versions'][0]['types'][0]['strategy']=='side'
    subprocess.run(['clang-18','-shared','-fPIC',tmp_path/'old.c',result['versions'][0]['ir'],'-o',tmp_path/'check.so'],check=True)
    library=C.CDLL(str(tmp_path/'check.so'));library.update.argtypes=[C.c_ulong];library.update.restype=C.c_ulong
    assert library.update(5)==8+12+21
    assert library.update(2)==10+14+25
    del version['new_btf']
    with pytest.raises(ValueError,match='automatic layout discovery requires'):
        ComponentVersion.prepare_layout_update([version],work=tmp_path/'bad',tools=tmp_path/'tools')


def test_discovered_representation_change_requires_epoch_before_any_fields(tmp_path):
    old=source(tmp_path,'old','struct state {unsigned a,pad;};struct state state;unsigned read(void){return state.a;}')
    new=source(tmp_path,'new','struct state {unsigned long a;};struct state state;unsigned long read(void){return state.a;}')
    version=dict(component=dict(id='read'),original_ir=old,new_ir=new,old_btf=btf(tmp_path,'old',old),new_btf=btf(tmp_path,'new',new))
    with pytest.raises(ValueError,match='owned migration epoch'):
        ComponentVersion.prepare_layout_update([version],work=tmp_path/'work',tools=tools(tmp_path))
    result=json.loads((tmp_path/'work/layout-update.json').read_text())
    assert result['versions'][0]['types'][0]['strategy']=='epoch'
    assert all(attempt['report']['status']=='inapplicable'for attempt in result['attempts'])


def test_explicit_rename_seed_and_unchanged_duplicate_names(tmp_path):
    tool=build('migrate/layout_types.cpp')
    old=source(tmp_path,'old','struct old {unsigned a,b;};struct old object;')
    new=source(tmp_path,'new','struct next {unsigned long a,b;};struct next object;')
    before=btf(tmp_path,'old',old);after=btf(tmp_path,'new',new)
    missing=subprocess.run([tool,old,new,tmp_path/'unmatched.json','--discover','--btf',before,after],capture_output=True,text=True)
    assert missing.returncode and 'unmatched original source type'in missing.stderr
    subprocess.run([tool,old,new,tmp_path/'report.json','old=next','--discover','--btf',before,after],check=True)
    row,=json.loads((tmp_path/'report.json').read_text())['types']
    assert (row['type'],row['target_type'],row['strategy'])==('old','next','epoch')
    # Separate C scopes can use one tag spelling for different layouts.
    # An unchanged set is not an ambiguous changed physical layout.
    ir=[]
    for label,body in [('a','unsigned a;'),('b','unsigned long a,b;')]:
        ir.append(source(tmp_path,label,'struct duplicate {'+body+'};struct duplicate '+label+';'))
    subprocess.run(['llvm-link-18',*ir,'-o',tmp_path/'both.bc'],check=True)
    subprocess.run([tool,tmp_path/'both.bc',tmp_path/'both.bc',tmp_path/'same.json','--discover','--btf',before,after],check=True)
    assert json.loads((tmp_path/'same.json').read_text())['types']==[]


def test_alignment_change_cannot_hide_in_an_identical_btf_layout(tmp_path):
    tool=build('migrate/layout_types.cpp')
    old=source(tmp_path,'old','struct state {unsigned long value;char pad[56];};struct state state;')
    new=source(tmp_path,'new','struct state {unsigned long value;char pad[56];} __attribute__((aligned(64)));struct state state;')
    before=btf(tmp_path,'old',old);after=btf(tmp_path,'new',new)
    for selected in [[],['state=state']]:
        result=subprocess.run([tool,old,new,tmp_path/'report.json',*selected,
            *([]if selected else['--discover']),'--btf',before,after],capture_output=True,text=True)
        assert result.returncode and 'source alignment or member contract'in result.stderr
