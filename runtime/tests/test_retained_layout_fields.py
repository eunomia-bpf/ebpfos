"""Scalar field policies leave retained pointer/aggregate storage in place."""
import ctypes
import json
from pathlib import Path
import subprocess

from tests.toolchain import build


def test_added_scalars_leave_retained_state_native(tmp_path):
    tool=build('migrate/side_fields.cpp')
    common='''typedef unsigned long word;
struct guard {struct guard *next,*prev;word refs;};
struct cookie {word magic,inverse;};
'''
    before='''struct object {word value;struct guard *guard;struct cookie cookie;};
struct object state={.value=3};
word update(word x){state.value+=x;return state.value;}
'''
    after='''struct object {word extra;struct cookie cookie;struct guard *guard;word value;};
struct object state={.extra=7,.value=999};
word update(word x){state.value+=x;state.extra+=2*x;return state.value+state.extra;}
'''
    def compile(label,source):
        path=tmp_path/(label+'.c');path.write_text(common+source)
        subprocess.run(['clang-18','-O1','-g','-fPIC','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
    compile('old',before);compile('new',after)
    command=[tool,tmp_path/'old.bc',tmp_path/'new.bc',tmp_path/'result.bc',tmp_path/'report.json']
    subprocess.run(command,check=True)
    report=json.loads((tmp_path/'report.json').read_text())
    assert [(s['object'],s['field'])for s in report['storage']]==[('state','extra')]
    ir=subprocess.check_output(['llvm-dis-18',tmp_path/'result.bc','-o','-'],text=True)
    assert 'memcpy'not in ir and 'llvm.bpf'not in ir
    subprocess.run(['llc-18','-relocation-model=pic','-filetype=obj',tmp_path/'result.bc','-o',tmp_path/'result.o'],check=True)
    native=tmp_path/'native.c';native.write_text(common+before.replace('word update(word x){state.value+=x;return state.value;}',''))
    subprocess.run(['clang-18','-shared','-fPIC',native,tmp_path/'result.o','-o',tmp_path/'result.so'],check=True)
    lib=ctypes.CDLL(str(tmp_path/'result.so'))
    class Cookie(ctypes.Structure):_fields_=[('magic',ctypes.c_ulong),('inverse',ctypes.c_ulong)]
    class Object(ctypes.Structure):_fields_=[('value',ctypes.c_ulong),('guard',ctypes.c_void_p),('cookie',Cookie)]
    state=Object.in_dll(lib,'state');state.guard=0x12345678;state.cookie.magic=0xfeed;state.cookie.inverse=0xf00d
    retained=bytes(state)[8:]
    lib.update.argtypes=[ctypes.c_ulong];lib.update.restype=ctypes.c_ulong
    assert lib.update(5)==8+17
    assert lib.update(2)==10+21
    assert state.value==10 and bytes(state)[8:]==retained
    # No changed or added pointer/aggregate representation is admitted merely
    # because its bytes are not accessed by the candidate's scalar functions.
    for body in [after.replace('struct guard *guard','const struct guard *guard'),
                 after.replace('struct cookie cookie','word cookie'),
                 after.replace('word extra','void *extra').replace('.extra=7','.extra=0')
                      .replace('state.extra+=2*x;','').replace('+state.extra',''),
                 after.replace('return state.value+state.extra;','return state.guard!=0;')]:
        compile('new',body)
        failed=subprocess.run(command,capture_output=True,text=True)
        assert failed.returncode,body


def test_core_scalars_keep_retained_source_types(tmp_path):
    tool=build('migrate/core_fields.cpp')
    header='typedef unsigned long word;struct guard {word lock,refs;};struct cookie {word data[2];};\n'
    for label,body in [('old','word value;struct guard *guard;struct cookie cookie;word other;'),
                       ('new','struct cookie cookie;word other;struct guard *guard;word value;')]:
        source=tmp_path/(label+'.c');source.write_text(header+'struct object {'+body+'};\n'
            'struct object state;word update(word x){state.value+=x;return state.value+state.other;}\n')
        subprocess.run(['clang-18','-O1','-g','-target','bpf','-emit-llvm','-c',source,'-o',tmp_path/(label+'.bc')],check=True)
    subprocess.run([tool,tmp_path/'old.bc',tmp_path/'new.bc',tmp_path/'result.bc',tmp_path/'report.json'],check=True)
    report=json.loads((tmp_path/'report.json').read_text())
    assert {r['field']for r in report['relocations']}=={'value','other'}
    subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',tmp_path/'result.bc','-o',tmp_path/'result.o'],check=True)

    # A relocated scalar cannot authorize a changed retained pointer contract.
    source=tmp_path/'new.c';source.write_text(source.read_text().replace('struct guard *guard','const struct guard *guard'))
    subprocess.run(['clang-18','-O1','-g','-target','bpf','-emit-llvm','-c',source,'-o',tmp_path/'new.bc'],check=True)
    refused=subprocess.run([tool,tmp_path/'old.bc',tmp_path/'new.bc',tmp_path/'rejected.bc',tmp_path/'rejected.json'],capture_output=True,text=True)
    assert refused.returncode and 'representation requires migration'in refused.stderr
