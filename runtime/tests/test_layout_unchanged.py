"""Unchanged source layouts do not need BPF-only field transformations."""
import ctypes as C
import subprocess

import pytest
from runtime.link.component_version import ComponentVersion
from runtime.tests.test_layout_update import tools
from runtime.tests.test_layout_meaning import meaning_policy


def native_source(work,name,body):
    source=work/(name+'.c');source.write_text(body);ir=source.with_suffix('.bc')
    subprocess.run(['clang-18','-O1','-g','-fPIC','-emit-llvm','-c',source,'-o',ir],check=True)
    return source,ir


def test_unchanged_native_layout_keeps_pointer_accesses(tmp_path):
    declaration='struct state {unsigned long value;struct state *next;};\n'
    source,ir=native_source(tmp_path,'source',declaration+
        'unsigned long inspect(struct state *p){return p?p->next->value:0;}\n')
    schema=tmp_path/'schema.o'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',source,'-o',schema],check=True)
    version=dict(component=dict(id='inspect'),original_ir=ir,new_ir=ir,old_btf=schema,new_btf=schema)
    result=ComponentVersion.prepare_layout_update([version],work=tmp_path/'prepared',tools=tools(tmp_path))
    assert result['strategy']=='fields'and result['attempts']==[]and 'callbacks'not in result
    assert result['versions'][0]['types']==[]
    assert result['versions'][0]['ir']==str(ir)
    subprocess.run(['clang-18','-shared','-fPIC',result['versions'][0]['ir'],'-o',tmp_path/'native.so'],check=True)
    library=C.CDLL(str(tmp_path/'native.so'))
    class State(C.Structure):pass
    State._fields_=[('value',C.c_ulong),('next',C.POINTER(State))]
    last=State(47,None);first=State(23,C.pointer(last))
    library.inspect.argtypes=[C.POINTER(State)];library.inspect.restype=C.c_ulong
    assert library.inspect(C.pointer(first))==47 and library.inspect(None)==0
    # Explicit selected scope also retains an unchanged complete source record.
    result=ComponentVersion.prepare_layout_update([dict(version,types={'state':'state'})],
        work=tmp_path/'explicit',tools=tmp_path/'tools')
    assert result['attempts']==[]and result['versions'][0]['types'][0]['strategy']=='unchanged'
    assert result['versions'][0]['ir']==str(ir)


def test_opaque_native_component_can_join_a_meaning_epoch(tmp_path,monkeypatch):
    changed,epoch=meaning_policy(tmp_path)
    _,ir=native_source(tmp_path,'opaque','unsigned long opaque(unsigned long n){asm volatile("" : "+r"(n));return n;}\n')
    holder=dict(component=dict(id='opaque'),original_ir=ir,new_ir=ir,types={})
    epoch=dict(epoch,plan=dict(epoch['plan'],components=['state','opaque']))
    calls=[]
    def group(cls,populations,**options):calls.append((populations,options));return options['out']
    monkeypatch.setattr(ComponentVersion,'build_population_epoch',classmethod(group))
    prepared=tools(tmp_path)
    result=ComponentVersion.prepare_layout_update([changed,holder],work=tmp_path/'prepared',tools=prepared,epoch=epoch,migration_tool='unused')
    assert result['strategy']=='epoch'and len(calls)==2
    native,=[v for v in result['versions']if v['component']=='opaque']
    assert native['ir']==str(ir)and native['types']==[]
    assert not any(a['component']=='opaque'for a in result['attempts'])
    calls.clear()
    with pytest.raises(ValueError,match='meaning change lacks a selected complete source type'):
        ComponentVersion.prepare_layout_update([holder],work=tmp_path/'missing-source',tools=prepared,epoch=epoch,migration_tool='unused')
    assert not calls
