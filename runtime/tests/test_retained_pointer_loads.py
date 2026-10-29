"""Pointer loads keep their original provenance across field relocation."""
import ctypes as C
import json
from pathlib import Path
import subprocess

from tests.toolchain import build


def compile_ir(work,name,body,target=None):
    source=work/(name+'.c');source.write_text(body);out=work/(name+'.bc')
    subprocess.run(['clang-18','-O1','-g','-fPIC',*(['-target',target]if target else[]),
                    '-emit-llvm','-c',source,'-o',out],check=True)
    return out


def test_side_pointer_loads_preserve_nulls_and_native_state(tmp_path):
    tool=build('migrate/side_fields.cpp')
    common='typedef unsigned long word;struct guard {word value;};\n'
    old='''struct object {word value;struct guard *guard;};struct object state={.value=3};
word update(word x){state.value+=x;return state.value+(state.guard!=0);}
'''
    new='''struct object {struct guard *guard;word extra,value;};struct object state={.extra=7,.value=999};
word update(word x){state.value+=x;state.extra+=2*x;return state.value+state.extra+(state.guard!=0);}
'''
    before=compile_ir(tmp_path,'old',common+old);after=compile_ir(tmp_path,'new',common+new)
    def lower(source):return subprocess.run([tool,before,source,tmp_path/'out.bc',tmp_path/'report.json'],capture_output=True,text=True)
    result=lower(after);assert result.returncode==0,result.stderr
    subprocess.run(['llc-18','-relocation-model=pic','-filetype=obj',tmp_path/'out.bc','-o',tmp_path/'out.o'],check=True)
    source=tmp_path/'native.c';source.write_text(common+old[:old.index('word update')])
    subprocess.run(['clang-18','-shared','-fPIC',source,tmp_path/'out.o','-o',tmp_path/'out.so'],check=True)
    library=C.CDLL(str(tmp_path/'out.so'))
    class Object(C.Structure):_fields_=[('value',C.c_ulong),('guard',C.c_void_p)]
    state=Object.in_dll(library,'state');library.update.argtypes=[C.c_ulong];library.update.restype=C.c_ulong
    assert library.update(5)==8+17
    state.guard=0x12345678
    assert library.update(2)==10+21+1 and state.guard==0x12345678
    state.guard=None
    assert library.update(0)==10+21 and state.guard is None
    # Matching widths cannot turn a pointer into an integer or authorize a
    # different pointee graph. Candidate pointer stores remain unsupported.
    for number,body in enumerate([
        (common+new).replace('word value;};','unsigned value;};'),
        common+new.replace('state.extra+=2*x;','state.extra+=2*x;state.guard=0;'),
        common+new.replace('(state.guard!=0)','(*(word *)&state.guard!=0)'),
        common+new.replace('struct guard *guard','const struct guard *guard')]):
        result=lower(compile_ir(tmp_path,'bad'+str(number),body))
        assert result.returncode,body


def test_core_pointer_loads_keep_native_interface_and_volatile_access(tmp_path):
    tool=build('migrate/core_fields.cpp')
    common='typedef unsigned long word;struct guard {word value;};\n'
    old='struct object {word value;struct guard *guard;};'
    new='struct object {struct guard *guard;word value;};'
    body='''struct object state;
__attribute__((noinline)) word read_object(const struct object *p __attribute__((btf_decl_tag("arg:untrusted"))))
{return p->value+(p->guard!=0);}
word read_global(void){return state.value+(*(struct guard *volatile *)&state.guard!=0);}
'''
    before=compile_ir(tmp_path,'old',common+old+body,'bpf')
    after=compile_ir(tmp_path,'new',common+new+body,'bpf')
    result=subprocess.run([tool,before,after,tmp_path/'out.bc',tmp_path/'report.json'],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    rows=json.loads((tmp_path/'report.json').read_text())['relocations']
    assert sum(row['field']=='guard'for row in rows)==2
    assert all((row['source_offset'],row['native_offset'])==(0,8)for row in rows if row['field']=='guard')
    ir=subprocess.check_output(['llvm-dis-18',tmp_path/'out.bc','-o','-'],text=True)
    assert 'load volatile ptr' in ir and 'arg:untrusted' in ir
    # The access changes location; its pointer result remains a pointer load.
    assert 'ptrtoint'not in ir and 'inttoptr'not in ir
    subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',tmp_path/'out.bc','-o',tmp_path/'out.o'],check=True)

    # Clang 18 optimizes __atomic_load_n(pointer)!=NULL into an integer load.
    # This pass cannot recover that pointer view; it must retain the refusal.
    atomic=compile_ir(tmp_path,'atomic',common+new+body.replace(
        '(*(struct guard *volatile *)&state.guard!=0)','(__atomic_load_n(&state.guard,5)!=0)'),'bpf')
    result=subprocess.run([tool,before,atomic,tmp_path/'atomic-out.bc',tmp_path/'atomic-report.json'],capture_output=True,text=True)
    assert result.returncode and 'complete scalar or pointer field'in result.stderr
