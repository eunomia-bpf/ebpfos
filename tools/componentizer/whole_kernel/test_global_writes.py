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
struct cell { unsigned long a, b, c; };
extern const struct cell grid[2][5] __attribute__((section(".ksyms")));
void fetch(struct cell *out, unsigned char row, int column) { *out = grid[row][column]; }
void wide_copy(struct cell *out, long row, long column) { *out = grid[row][column]; }
const struct cell *cell_address(int row, int column) { return &grid[row][column]; }
struct bucket { unsigned id, slots[4]; };
extern struct bucket buckets[8] __attribute__((section(".ksyms")));
unsigned head(int offset) { return buckets[offset].slots[0]; }
unsigned short half(int offset) { return *(unsigned short *)buckets[offset].slots; }
unsigned *slots(int offset) { return buckets[offset].slots; }
void forwarded(int *pointer) { *pointer=1; }
void caller(void) { forwarded(&scalar); }
unsigned short distance(char *base, char *start, unsigned tail) {
    return (base + tail) - start;
}
unsigned short remaining(char *end, char *base, unsigned used) {
    return end - (base + used);
}
unsigned short span(char *end, unsigned tail, char *base, unsigned used) {
    return (end + tail) - (base + used);
}
unsigned short scaled(int *base, int *start, unsigned tail) {
    return (char *)(base + tail) - (char *)start;
}
'''


def test_global_writes(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE)
    bc=tmp_path/'source.bc'
    subprocess.run(['clang-18','-target','bpf','-O1','-g','-fno-inline',
                    '-emit-llvm','-c',source,'-o',bc],check=True)
    offsets = ['opt-18', '-load-pass-plugin='+str(toolchain.path('offsets.so')),
               '-passes=function(ebpfos-constant-pointer-offsets),verify', '-S', '-o', '-']
    ir = subprocess.check_output([*offsets, bc], text=True)
    body = ir.split('@distance(', 1)[1].split('}', 1)[0]
    assert 'base.distance = sub i64' in body and 'add i64 %base.distance,' in body
    assert 'sub i64 %base.distance,' in ir.split('@remaining(', 1)[1].split('}', 1)[0]
    span = ir.split('@span(', 1)[1].split('}', 1)[0]
    assert 'add i64 %base.distance,' in span and 'sub i64 %indexed.distance,' in span
    assert 'base.distance' not in ir.split('@scaled(', 1)[1].split('}', 1)[0]
    # A C frontend can already split a leading index. Exercise the retained
    # aggregate GEP directly, including a packed three-byte record stride.
    biased = '''
        target triple = "bpf"
        %table = type { i16, [8 x <{i8, i16}>] }
        define ptr @field(ptr %base, i8 %slot) {
            %i = zext i8 %slot to i64
            %index = add i64 %i, -1
            %p = getelementptr inbounds %table, ptr %base, i64 0, i32 1, i64 %index, i32 1
            ret ptr %p
        }
    '''
    for code in (biased, biased.replace('zext', 'sext'), biased.replace('-1', '1')):
        result = subprocess.check_output([*offsets, '-'], input=code, text=True)
        if code == biased:
            assert 'i64 %i, i32 1' in result and 'index.bias = getelementptr i8' in result
            assert ', i64 -3' in result and 'getelementptr inbounds' not in result
        else:
            assert 'i64 %index, i32 1' in result and 'index.bias' not in result
    run=subprocess.run([toolchain.path('test-whole_kernel-test_global_writes'),bc],
                       check=True,capture_output=True,text=True)
    assert set(run.stdout.splitlines()) == {
        'writer,unrelated', 'writer,write:kernel_global:scalar:0:4',
        'writer,write:kernel_global:bytes:7:1'}

    plugin = toolchain.path('offsets.so')
    slots = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(plugin),
        '-passes=function(ebpfos-constant-pointer-offsets),verify', '-S', '-o', '-'],
        text=True, input='''define i64 @slots(i64 %value) {
          %base = alloca [20 x i8], align 4
          %packed = alloca [20 x i8], align 4
          %field = getelementptr i8, ptr %base, i64 8
          %odd = getelementptr i8, ptr %packed, i64 4
          store volatile i64 %value, ptr %field, align 4
          %v = load volatile i64, ptr %odd, align 4
          ret i64 %v
        }''')
    assert '%base = alloca [20 x i8], align 8' in slots
    assert '%packed = alloca [20 x i8], align 4' in slots
    assert 'store volatile i64 %value, ptr %field, align 4' in slots
    # A volatile word at a misaligned slot displacement splits into
    # naturally aligned pieces; non-stack volatile words stay whole.
    mixed = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(plugin),
        '-passes=function(ebpfos-constant-pointer-offsets),verify', '-S', '-o', '-'],
        text=True, input='''define i64 @mixed(ptr %external, i64 %value) {
          %base = alloca [20 x i8], align 4
          %odd = getelementptr i8, ptr %base, i64 5
          store volatile i64 %value, ptr %odd, align 1
          %v = load volatile i64, ptr %odd, align 1
          store volatile i64 %value, ptr %external, align 1
          store volatile i32 7, ptr %base, align 4
          ret i64 %v
        }''')
    body = mixed.split('@mixed(', 1)[1].split('}', 1)[0]
    assert 'load volatile i8' in body and 'load volatile i16' in body and 'load volatile i32' in body
    assert 'load volatile i64' not in body
    assert body.count('store volatile i64') == 1
    assert 'store volatile i64 %value, ptr %external, align 1' in body
    assert 'store volatile i32' in body
    # Retained aggregate GEPs with a one-based zext index keep the unsigned
    # index visible; a signed or positive bias stays as it was.
    biased = '''
        target triple = "bpf"
        %table = type { i16, [8 x <{i8, i16}>] }
        define ptr @field(ptr %base, i8 %slot) {
            %i = zext i8 %slot to i64
            %index = add i64 %i, -1
            %p = getelementptr inbounds %table, ptr %base, i64 0, i32 1, i64 %index, i32 1
            ret ptr %p
        }
    '''
    offsets = ['opt-18', '-load-pass-plugin='+str(plugin),
               '-passes=function(ebpfos-constant-pointer-offsets),verify', '-S', '-o', '-']
    for code in (biased, biased.replace('zext', 'sext'), biased.replace('-1', '1')):
        result = subprocess.check_output([*offsets, '-'], input=code, text=True)
        if code == biased:
            assert 'i64 %i, i32 1' in result and 'index.bias = getelementptr i8' in result
            assert ', i64 -3' in result and 'getelementptr inbounds' not in result
        else:
            assert 'i64 %index, i32 1' in result and 'index.bias' not in result
    image = tmp_path/'image.o'
    for storage, expected in [('unsigned char bytes[16]', 1), ('unsigned char bytes[32]', 0),
                              ('unsigned short bytes[16]', 0), ('unsigned char other[16]', 0),
                              ('struct row {unsigned key, value;} rows[8]', 5),
                              ('unsigned long words[4]', 1), ('unsigned long words[8]', 0),
                              ('struct group {unsigned id; struct row {unsigned key, value;} entry;} groups[8]', 1),
                              ('const struct cell {unsigned long a,b,c;} grid[2][5]', 1),
                              ('const struct cell {unsigned long a,b,c;} grid[10]', 1),
                              ('const struct cell {unsigned long a,b,c;} grid[9]', 0),
                              ('const struct cell {unsigned long a,b;} grid[10]', 0),
                              ('struct bucket {unsigned id, slots[4];} buckets[8]', 1),
                              ('struct bucket {unsigned id, slots[3];} buckets[8]', 0),
                              ('struct row {unsigned long key;} rows[8]', 0)]:
        subprocess.run(['clang-18', '-target', 'bpf', '-g', '-c', '-x', 'c', '-', '-o', image],
                       input=storage+';', text=True, check=True)
        ir = subprocess.check_output([*offsets, bc],
            env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, text=True)
        assert ir.count('urem i64') == expected
        if 'grid' in storage and expected:
            body = ir.split('@fetch(', 1)[1].split('}', 1)[0]
            assert 'urem i64 %array.cell.index, 10' in body and 'i64 0, i64 0, i64 %array.access.index' in body
        for name in ('address', 'loaded', 'partial', 'escaped', 'narrow', 'member',
                     'selected_address', 'wide_copy', 'cell_address', 'half', 'slots'):
            assert 'urem' not in ir.split('@'+name+'(', 1)[1].split('}', 1)[0]
