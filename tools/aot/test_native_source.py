"""Non-LTO inputs follow their native compilation and object namespaces."""
from pathlib import Path
import shlex
import subprocess
import pytest

from tools.aot.build import ROOT, capture_native_sources, compile_pass


@pytest.fixture(scope='module')
def namespace_tool(tmp_path_factory):
    tool = tmp_path_factory.mktemp('prefix-ir')/'prefix-ir'
    compile_pass(ROOT/'tools/componentizer/native_set/namespace_private_bodies.cpp', tool, plugin=False, libraries=('all',))
    return tool


def test_objcopy_namespace_preserves_data_assembly_and_debug_linkage(tmp_path, namespace_tool):
    source = tmp_path/'source.c'
    source.write_text(r'''
long global=41, rax=17, eax=13, b_global=5;
extern const char message[];
asm(".pushsection .rodata\n.globl message\nmessage:\n.asciz \"global\"\n.popsection\n");
long read_value(long x) {
  long *p;
  asm("leaq global(%%rip), %0" : "=r"(p));
  asm volatile("xorl %%eax, %%eax" ::: "eax");
  return *p+x+rax+eax;
}
long *address(void) {
  long *p;
  asm("movabsq $global, %0" : "=r"(p));
  return p;
}
const char *text(void) { return message; }
''')
    original, ir = tmp_path/'original.o', tmp_path/'source.bc'
    flags = ['clang-18', '-O2', '-g', '-gdwarf-4', '-fPIC', '-c', source]
    subprocess.run([*flags, '-o', original], check=True)
    subprocess.run([*flags, '-emit-llvm', '-o', ir], check=True)
    native = tmp_path/'native.o'
    subprocess.run(['llvm-objcopy-18', '--prefix-symbols=a_', original, native], check=True)
    transformed = tmp_path/'prefixed.bc'
    subprocess.run([namespace_tool, '--prefix', ir, 'b_', transformed], check=True)
    candidate = tmp_path/'candidate.o'
    subprocess.run(['clang-18', '-O2', '-fPIC', '-c', transformed, '-o', candidate], check=True)
    disassembly = subprocess.check_output(['llvm-dis-18', transformed, '-o', '-'], text=True)
    assert 'linkageName: "b_read_value"' in disassembly
    main = tmp_path/'main.c'
    main.write_text('''
#include <string.h>
extern long a_global,b_global,b_b_global;
long a_read_value(long),b_read_value(long);
long *a_address(void),*b_address(void);
const char *a_text(void),*b_text(void);
int main(void) {
  for(long x=-7;x<19;x++) {
    a_global=b_global=x*3;
    if(a_read_value(x)!=b_read_value(x) || b_read_value(x)!=x*4+30)return 1;
    if(a_address()!=&a_global || b_address()!=&b_global)return 2;
  }
  return b_b_global!=5 || strcmp(a_text(),"global") || strcmp(b_text(),"global");
}
''')
    executable = tmp_path/'check'
    subprocess.run(['clang-18', '-no-pie', main, native, candidate, '-o', executable], check=True)
    subprocess.run([executable], check=True)


def test_native_inputs_replay_both_object_namespaces_and_skip_lto_and_assembly(tmp_path, namespace_tool):
    work, output = tmp_path/'work', tmp_path/'inputs'
    work.mkdir()
    source = work/'source.c'
    source.write_text('long value; long read_value(long x){return value+x;}')
    command = ['clang-18', '-O1', '-g', '-c', '-o', 'base.o', 'source.c']
    subprocess.run(command, cwd=work, check=True)
    (work/'.base.o.cmd').write_text('savedcmd_base.o := '+shlex.join(command)+'\n')
    for name in ('one', 'two'):
        command = ['llvm-objcopy-18', '--prefix-symbols='+name+'_', 'base.o', name+'.o']
        subprocess.run(command, cwd=work, check=True)
        (work/('.'+name+'.o.cmd')).write_text('savedcmd_'+name+'.o := '+shlex.join(command)+'\n')
    subprocess.run(['clang-18', '-flto', '-c', source, '-o', work/'lto.o'], check=True)
    assembly = work/'entry.S'
    assembly.write_text('.text\n.globl assembly_entry\nassembly_entry:\nret\n')
    command = ['clang-18', '-c', '-o', 'entry.o', 'entry.S']
    subprocess.run(command, cwd=work, check=True)
    (work/'.entry.o.cmd').write_text('savedcmd_entry.o := '+shlex.join(command)+'\n')
    subprocess.run(['llvm-ar-18', 'rcsT', 'vmlinux.a', 'one.o', 'two.o', 'lto.o', 'entry.o'],
                   cwd=work, check=True)
    modules = capture_native_sources(work, output, namespace_tool)
    assert {path.name for path in modules} == {'one.bc', 'two.bc'}
    for path in modules:
        text = subprocess.check_output(['llvm-dis-18', path, '-o', '-'], text=True)
        assert '@'+path.stem+'_read_value(' in text
