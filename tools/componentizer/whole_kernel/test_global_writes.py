"""Native symbol write facts stay local to actual source stores."""
from tools import toolchain
import os
import subprocess

SOURCE = r'''
extern int scalar __attribute__((section(".ksyms")));
extern unsigned char bytes[16] __attribute__((section(".ksyms")));
extern int readonly __attribute__((section(".ksyms")));
static int local;
__attribute__((btf_decl_tag("unrelated")))
void writer(int value) { scalar=value; bytes[7]=value; local=value; }
int reader(void) { return scalar+bytes[7]+local+readonly; }
void variable(unsigned offset) { bytes[offset&15]=1; }
int indexed(int offset) { return bytes[offset]; }
int loaded(const int *offset) { return bytes[*offset]; }
unsigned char *address(int offset) { return &bytes[offset]; }
struct row { unsigned key, value; };
extern struct row rows[8] __attribute__((section(".ksyms")));
unsigned field(int offset) { return rows[offset].value; }
unsigned first(int offset) { return rows[offset].key; }
unsigned selected(int a, int b, int pick) {
    return *(pick ? &rows[a].key : &rows[b].value);
}
unsigned *selected_address(int a, int b, int pick) {
    return pick ? &rows[a].key : &rows[b].value;
}
unsigned char partial(int offset) { return *(unsigned char *)&rows[offset]; }
struct row *escaped(int offset) { return rows + offset; }
void replace(int offset, unsigned long bits) {
    __builtin_memcpy(&rows[offset], &bits, sizeof bits);
}
extern unsigned long words[4] __attribute__((section(".ksyms")));
void mark(unsigned index) { __atomic_fetch_or(&words[index], 1, __ATOMIC_SEQ_CST); }
struct group { unsigned id; struct row entry; };
extern struct group groups[8] __attribute__((section(".ksyms")));
unsigned nested(int offset) { return groups[offset].entry.key; }
unsigned short narrow(int offset) { return *(unsigned short *)&groups[offset].entry; }
struct row *member(int offset) { return &groups[offset].entry; }
struct bucket { unsigned id, slots[4]; };
extern struct bucket buckets[8] __attribute__((section(".ksyms")));
unsigned head(int offset) { return buckets[offset].slots[0]; }
unsigned short half(int offset) { return *(unsigned short *)buckets[offset].slots; }
unsigned *slots(int offset) { return buckets[offset].slots; }
void forwarded(int *pointer) { *pointer=1; }
void caller(void) { forwarded(&scalar); }
'''


def test_global_writes(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE)
    bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-fno-inline',
                    '-emit-llvm','-c',source,'-o',bc],check=True)
    run=subprocess.run([toolchain.path('test-whole_kernel-test_global_writes'),bc],
                       check=True,capture_output=True,text=True)
    assert set(run.stdout.splitlines()) == {
        'writer,unrelated', 'writer,write:kernel_global:scalar:0:4',
        'writer,write:kernel_global:bytes:7:1'}

    plugin = toolchain.path('offsets.so')
    image = tmp_path/'image.o'
    for storage, expected in [('unsigned char bytes[16]', 1), ('unsigned char bytes[32]', 0),
                              ('unsigned short bytes[16]', 0), ('unsigned char other[16]', 0),
                              ('struct row {unsigned key, value;} rows[8]', 5),
                              ('unsigned long words[4]', 1), ('unsigned long words[8]', 0),
                              ('struct group {unsigned id; struct row {unsigned key, value;} entry;} groups[8]', 1),
                              ('struct bucket {unsigned id, slots[4];} buckets[8]', 1),
                              ('struct bucket {unsigned id, slots[3];} buckets[8]', 0),
                              ('struct row {unsigned long key;} rows[8]', 0)]:
        subprocess.run(['clang-18', '-target', 'bpf', '-g', '-c', '-x', 'c', '-', '-o', image],
                       input=storage+';', text=True, check=True)
        ir = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(plugin),
            '-passes=function(ebpfos-constant-pointer-offsets),verify', bc, '-S', '-o', '-'],
            env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, text=True)
        assert ir.count('urem i64') == expected
        for name in ('address', 'loaded', 'partial', 'escaped', 'narrow', 'member',
                     'selected_address', 'half', 'slots'):
            assert 'urem' not in ir.split('@'+name+'(', 1)[1].split('}', 1)[0]
