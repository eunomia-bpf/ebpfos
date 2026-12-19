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
struct cell { unsigned long a, b, c; };
extern const struct cell grid[2][5] __attribute__((section(".ksyms")));
void fetch(struct cell *out, unsigned char row, int column) { *out = grid[row][column]; }
void wide_copy(struct cell *out, long row, long column) { *out = grid[row][column]; }
const struct cell *cell_address(int row, int column) { return &grid[row][column]; }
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
                              ('struct row {unsigned key, value;} rows[8]', 1),
                              ('const struct cell {unsigned long a,b,c;} grid[2][5]', 1),
                              ('const struct cell {unsigned long a,b,c;} grid[10]', 1),
                              ('const struct cell {unsigned long a,b,c;} grid[9]', 0),
                              ('const struct cell {unsigned long a,b;} grid[10]', 0),
                              ('struct row {unsigned long key;} rows[8]', 0)]:
        subprocess.run(['clang-18', '-target', 'bpf', '-g', '-c', '-x', 'c', '-', '-o', image],
                       input=storage+';', text=True, check=True)
        ir = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(plugin),
            '-passes=function(ebpfos-constant-pointer-offsets),verify', bc, '-S', '-o', '-'],
            env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, text=True)
        assert ir.count('urem i64') == expected
        if 'grid' in storage and expected:
            body = ir.split('@fetch(', 1)[1].split('}', 1)[0]
            assert 'urem i64 %array.cell.index, 10' in body and 'i64 0, i64 0, i64 %array.access.index' in body
        for name in ('address', 'loaded', 'wide_copy', 'cell_address'):
            assert 'urem' not in ir.split('@'+name+'(', 1)[1].split('}', 1)[0]
