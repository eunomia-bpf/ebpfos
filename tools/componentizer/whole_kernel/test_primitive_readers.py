"""Original primitive reader contracts remain read-only and preserve source roles."""
from tools import toolchain
from tools.aot.elf import btf_types
import os
import subprocess

SOURCE=r'''
unsigned byte(const unsigned char *p) { return *p; }
unsigned word(const volatile unsigned *p) { return *p; }
unsigned offset(const unsigned char *p,unsigned n) { return p[n]; }
unsigned forward(const unsigned char *p) { return byte(p); }
unsigned nullable(const unsigned char *p) { return p ? *p : 0; }
void writer(unsigned *p) { *p=17; }
unsigned mixed(unsigned *p) { unsigned n=*p;*p=17;return n; }
void escape(const unsigned *p) { extern void save(const unsigned *);save(p); }
const unsigned *return_pointer(const volatile unsigned *p) { (void)*p;return (const unsigned *)p; }
unsigned pointer_load(unsigned **p) { return **p; }
struct record {unsigned field;};
unsigned record(const struct record *p) { return p->field; }
unsigned explicit_role(const unsigned *p __attribute__((btf_decl_tag("arg:nonnull")))) {return *p;}
unsigned unused(const unsigned *p) {return 17;}
'''

def test_primitive_readers(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE);bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-fno-inline',
                    '-fno-delete-null-pointer-checks','-emit-llvm','-c',source,'-o',bc],check=True)
    run=subprocess.run([toolchain.path('test-whole_kernel-test_primitive_readers'),bc],
                       capture_output=True,text=True,check=True)
    assert set(run.stdout.splitlines())=={
        'byte,1,arg:untrusted','word,1,arg:untrusted','offset,1,arg:untrusted',
        'forward,1,arg:untrusted','nullable,1,arg:untrusted',
        'explicit_role,1,arg:nonnull'}

    # A call contract keeps only checked requirements, not LLVM nonnull hints.
    source = tmp_path / 'arguments.c'
    source.write_text(r"""
struct bpf_subprog_arg_info { int mem_size_reg, user_address; } layout;
#define TAG(t) __attribute__((btf_decl_tag(t)))
#define HINT __attribute__((nonnull(1)))
extern void consume(unsigned *);
HINT void escape(unsigned *p) { consume(p); }
__attribute__((noinline)) unsigned bytes(const char *p TAG("arg:sz:1") TAG("arg:readonly"),
                                       unsigned long n) { return n ? *p : 0; }
HINT unsigned forward(const char *p, unsigned long n) { return bytes(p, n); }
unsigned declared(const char *p TAG("arg:nonnull"), unsigned long n) { return bytes(p, n); }
""")
    ir, image, bound = (tmp_path / name for name in ('args.ll', 'args.o', 'bound.bc'))
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-S', '-emit-llvm',
                    source, '-o', ir], check=True)
    assert sum('nonnull' in line for line in ir.read_text().splitlines()
               if line.startswith('define ') and ('@forward(' in line or '@escape(' in line)) == 2
    emit = ['llc-18', '-filetype=obj', '-mtriple=bpf']
    subprocess.run([*emit, ir, '-o', image], check=True)
    plugin = toolchain.path('btf-types.so')
    subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin), '-passes=ebpfos-btf-call-types,verify',
                    ir, '-o', bound], env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, check=True)
    subprocess.run(['llvm-diff-18', ir, bound], check=True)
    subprocess.run([*emit, bound, '-o', image], check=True)
    types = btf_types(image)
    tags = {f['name']: {t['name'] for t in types.values() if t['kind'] == 17 and t['target'] == i}
            for i, f in types.items() if f['kind'] == 12}
    assert tags['escape'] == set()
    assert tags['forward'] == {'arg:sz:1', 'arg:readonly'}
    assert 'arg:nonnull' in tags['declared']
