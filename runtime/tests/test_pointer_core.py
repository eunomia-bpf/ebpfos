"""CO-RE retains native argument layouts, qualifiers and existing NULL tests."""
import json
from pathlib import Path
import subprocess

from tests.toolchain import build


def test_record_arguments_relocate_without_changing_pointer_contracts(tmp_path):
    tool=build('migrate/core_fields.cpp')
    header='''typedef unsigned long word;struct cookie {word magic,inverse;};
struct object {
#if NEW
 struct cookie cookie;word other;word *owner;word value;
#else
 word value;word *owner;struct cookie cookie;word other;
#endif
};
'''
    body='''__attribute__((noinline)) word read_fields(const struct object *p __attribute__((btf_decl_tag("arg:untrusted"))),word x)
{if(!p)return 0;return p->value+x+3*p->other;}
'''
    def source(name,new,contents=header+body):
        p=tmp_path/(name+'.c');p.write_text(contents)
        subprocess.run(['clang-18','-O1','-g','-target','bpf','-emit-llvm','-DNEW='+str(new),'-c',p,'-o',tmp_path/(name+'.bc')],check=True)
        return tmp_path/(name+'.bc')
    original=source('old',0);updated=source('new',1)
    def lower(path):return subprocess.run([tool,original,path,tmp_path/'out.bc',tmp_path/'out.json'],capture_output=True,text=True)
    result=lower(updated);assert result.returncode==0,result.stderr
    relocations=json.loads((tmp_path/'out.json').read_text())['relocations']
    assert {(r['field'],r['source_offset'],r['native_offset'])for r in relocations}=={('value',32,0),('other',16,32)}
    assert all(r['function']=='read_fields'and r['argument']==1 for r in relocations)
    ir=subprocess.check_output(['llvm-dis-18',tmp_path/'out.bc','-o','-'],text=True)
    assert 'icmp eq ptr %0, null'in ir or 'icmp eq ptr %p, null'in ir
    assert 'btf_decl_tag'in ir and 'arg:untrusted'in ir
    # The native interface's debug pointer describes old offsets. CO-RE keeps
    # the distinct changed record on its access intrinsics.
    assert 'offset: 256'in ir and 'offset: 128'in ir
    subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',tmp_path/'out.bc','-o',tmp_path/'out.o'],check=True)
    variants=[
        (header.replace('word *owner','const word *owner')+body,'representation'),
        (header+body.replace('const struct object *p','volatile struct object *p'),'contract'),
        (header.replace('word value','unsigned value')+body,'representation'),
        (header+'extern void escape(const struct object *);\n'+body.replace('return p->value','escape(p);return p->value'),'contract'),
    ]
    for n,(contents,reason)in enumerate(variants):
        result=lower(source('bad'+str(n),1,contents))
        assert result.returncode and reason in result.stderr,result.stderr
