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
    ir = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(toolchain.path('offsets.so')),
        '-passes=function(ebpfos-constant-pointer-offsets),verify', bc, '-S', '-o', '-'], text=True)
    body = ir.split('@distance(', 1)[1].split('}', 1)[0]
    assert 'base.distance = sub i64' in body and 'add i64 %base.distance,' in body
    assert 'sub i64 %base.distance,' in ir.split('@remaining(', 1)[1].split('}', 1)[0]
    span = ir.split('@span(', 1)[1].split('}', 1)[0]
    assert 'add i64 %base.distance,' in span and 'sub i64 %indexed.distance,' in span
    assert 'base.distance' not in ir.split('@scaled(', 1)[1].split('}', 1)[0]
    # Retained integer expressions can have either association after optimization.
    for inner, outer, expected in [
        ('add i64 %i, %q', 'sub nsw i64 %p, %t', 'sub'),
        ('sub i64 %i, %q', 'add nuw i64 %t, %p', 'add'),
        ('sub i64 %q, %i', 'add i64 %t, %p', None),
    ]:
        fragment = f'''define i32 @delta(ptr %a, ptr %b, i32 %n) {{
          %p = ptrtoint ptr %a to i64
          %q = ptrtoint ptr %b to i64
          %i = zext i32 %n to i64
          %t = {inner}
          %v = {outer}
          %d = trunc i64 %v to i32
          ret i32 %d
        }}'''
        result = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(toolchain.path('offsets.so')),
            '-passes=function(ebpfos-constant-pointer-offsets),verify', '-S', '-o', '-'],
            text=True, input=fragment)
        if expected:
            assert f'%v = {expected} i64 %base.distance, %i' in result
        else:
            assert 'base.distance' not in result
    run=subprocess.run([toolchain.path('test-whole_kernel-test_global_writes'),bc],
                       check=True,capture_output=True,text=True)
    assert set(run.stdout.splitlines()) == {
        'writer,unrelated', 'writer,write:kernel_global:scalar:0:4',
        'writer,write:kernel_global:bytes:7:1'}

    plugin = toolchain.path('offsets.so')
    for pred, arms, split in [('ne', 'true, i1 %b', True), ('eq', '%b, i1 false', True),
                              ('ne', '%b, i1 false', False), ('ne', 'true, i1 %flag', False)]:
        fragment = f'''target triple = "bpf"
        define i1 @test(ptr %p, ptr %q, i1 %flag) {{
          %a = icmp {pred} ptr %p, null
          %b = icmp {pred} ptr %q, null
          %v = select i1 %a, i1 {arms}
          ret i1 %v
        }}'''
        out = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(plugin),
            '-passes=function(ebpfos-constant-pointer-offsets),verify', '-S', '-o', '-'],
            text=True, input=fragment)
        assert ('freeze i1 %a' in out) == split
        assert ('select i1 %a' in out) != split
        assert out.count('icmp ') == 2
        if split:
            branch = fragment.replace('ret i1 %v', '''br i1 %v, label %yes, label %no
            yes:
              %y = phi i1 [ %flag, %0 ]
              ret i1 %y
            no:
              %n = phi i1 [ %flag, %0 ]
              ret i1 %n''')
            out = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(plugin),
                '-passes=function(ebpfos-constant-pointer-offsets),verify', '-S', '-o', '-'],
                text=True, input=branch)
            assert 'br i1 %a,' in out and 'br i1 %b,' in out
            assert out.count('[ %flag,') == 3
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
    image = tmp_path/'image.o'
    for storage, expected in [('unsigned char bytes[16]', 1), ('unsigned char bytes[32]', 0),
                              ('unsigned short bytes[16]', 0), ('unsigned char other[16]', 0),
                              ('struct row {unsigned key, value;} rows[8]', 5),
                              ('unsigned long words[4]', 1), ('unsigned long words[8]', 0),
                              ('struct group {unsigned id; struct row {unsigned key, value;} entry;} groups[8]', 1),
                              ('struct row {unsigned long key;} rows[8]', 0)]:
        subprocess.run(['clang-18', '-target', 'bpf', '-g', '-c', '-x', 'c', '-', '-o', image],
                       input=storage+';', text=True, check=True)
        ir = subprocess.check_output(['opt-18', '-load-pass-plugin='+str(plugin),
            '-passes=function(ebpfos-constant-pointer-offsets),verify', bc, '-S', '-o', '-'],
            env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, text=True)
        assert ir.count('urem i64') == expected
        for name in ('address', 'loaded', 'partial', 'escaped', 'narrow', 'member', 'selected_address'):
            assert 'urem' not in ir.split('@'+name+'(', 1)[1].split('}', 1)[0]
