"""Added fields keep native aliases and the original atomic memory operations."""
import ctypes
import json
from pathlib import Path
import subprocess

from tests.toolchain import build


def test_static_added_fields(tmp_path):
    tool = build('migrate/side_fields.cpp')
    common = '''typedef unsigned long word;
struct unrelated { word *pointer; }; struct unrelated untouched;
word unrelated(void) { return untouched.pointer != 0; }
'''
    before = '''struct object { unsigned value; word count; };
struct object state = {3, 7};
'''
    after = '''struct object { word added; word count; unsigned value; };
struct object state = {.added=11, .count=999, .value=999};
word update(word x) {
 __atomic_fetch_add(&state.count, x, __ATOMIC_SEQ_CST);
 state.value += (unsigned)x; state.added += 2*x;
 return state.count + state.value + state.added;
}
'''
    for label, text in [('old', common+before), ('new', common+after)]:
        source = tmp_path/(label+'.c');source.write_text(text)
        subprocess.run(['clang-18','-O1','-g','-fPIC','-emit-llvm','-c',source,'-o',tmp_path/(label+'.bc')],check=True)
    command = [tool,tmp_path/'old.bc',tmp_path/'new.bc',tmp_path/'result.bc',tmp_path/'report.json']
    subprocess.run(command,check=True)
    report = json.loads((tmp_path/'report.json').read_text())
    assert [(s['object'],s['field']) for s in report['storage']] == [('state','added')]
    ir = subprocess.check_output(['llvm-dis-18',tmp_path/'result.bc','-o','-'],text=True)
    assert 'atomicrmw add' in ir and 'seq_cst' in ir
    # A second component with pointers is untouched rather than blocking this class.
    assert '@untouched = ' in ir
    subprocess.run(['llc-18','-relocation-model=pic','-filetype=obj',tmp_path/'result.bc','-o',tmp_path/'result.o'],check=True)
    native = tmp_path/'native.c'
    native.write_text('typedef unsigned long word;\n'+before)
    subprocess.run(['clang-18','-shared','-fPIC',native,tmp_path/'result.o','-o',tmp_path/'result.so'],check=True)
    library = ctypes.CDLL(str(tmp_path/'result.so'))
    class Native(ctypes.Structure):
        _fields_ = [('value',ctypes.c_uint),('count',ctypes.c_ulong)]
    state = Native.in_dll(library,'state')
    extra = ctypes.c_ulong.in_dll(library,'__side_state_added')
    library.update.argtypes = [ctypes.c_ulong];library.update.restype=ctypes.c_ulong
    assert library.update(5) == 12+8+21
    assert (state.value,state.count,extra.value)==(8,12,21)
    state.count=100;state.value=20
    assert library.update(2)==102+22+25
    # An escaping object cannot silently be split into copied storage.
    source = tmp_path/'escape.c'
    source.write_text(common+after+'struct object *escape(void) {return &state;}\n')
    subprocess.run(['clang-18','-O1','-g','-fPIC','-emit-llvm','-c',source,'-o',tmp_path/'new.bc'],check=True)
    refused = subprocess.run(command,capture_output=True,text=True)
    assert refused.returncode and 'escaping' in refused.stderr
