"""Read-only record arguments retain layout and never gain write authority."""
import os
from tools import toolchain
import subprocess
from runtime.link.image import compile_trusted

SOURCE=r'''
struct object {unsigned field;const unsigned *pointer;};
#define GLOBAL __attribute__((noinline))
GLOBAL unsigned scalar(const struct object *p) {return p->field;}
GLOBAL unsigned pointer(const struct object *p) {return *p->pointer;}
GLOBAL unsigned nullable(const struct object *p) {return p ? p->field : 0;}
GLOBAL unsigned forward(const struct object *p) {return scalar(p);}
GLOBAL unsigned writer(struct object *p) {p->field=17;return p->field;}
GLOBAL unsigned indirect_writer(struct object *p) {return writer(p);}
GLOBAL void escape(const struct object *p) {extern void save(const struct object *);save(p);}
GLOBAL const struct object *returned(const volatile struct object *p) {(void)p->field;return (void *)p;}
GLOBAL unsigned explicit_role(const struct object *p __attribute__((btf_decl_tag("arg:trusted")))) {return p->field;}
GLOBAL unsigned unused(const struct object *p) {return 17;}
GLOBAL void atomic(struct object *p) {__atomic_fetch_add(&p->field,1,__ATOMIC_RELAXED);}
GLOBAL void captured(const struct object *p) {extern const struct object *slot;slot=p;}
GLOBAL unsigned addr(const struct object *p) {return (unsigned long)p;}
GLOBAL unsigned unknown_nocapture(const struct object *p) {unsigned x=p->field;extern void unknown(const struct object *);unknown(p);return x;}
GLOBAL unsigned declared_reader(const struct object *p) {extern unsigned external_reader(const struct object *);return external_reader(p);}
GLOBAL unsigned user_role(const struct object __attribute__((btf_type_tag("user"))) *p) {return p->field;}

'''

def _check_read_descriptions(ir, image, bound, expected):
    plugin = toolchain.path('test-btf_type_pass-plugin')
    subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin),
                    '-passes=ebpfos-btf-native-object-descriptions,verify', ir, '-S', '-o', bound],
                   env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, check=True)
    emitted = bound.read_text()
    for name, count in expected:
        definition = next(line for line in emitted.splitlines()
                          if line.startswith('define ') and '@'+name+'(' in line)
        assert definition.count('"ebpfos.inferred.read.object"') == count, definition
    assert 'arg:untrusted' in emitted and 'arg:trusted' not in emitted
    subprocess.run(['llvm-diff-18', ir, bound], check=True)
    return emitted


def test_record_write_requests(tmp_path):
    source = tmp_path / 'requests.c'
    source.write_text(r"""
struct inner { unsigned count; };
struct owner { unsigned value, part, other; unsigned *pointer; struct inner item; unsigned end; } storage;
static __attribute__((noinline)) void add(struct inner *p) { p->count++; }
void nested(struct owner *p) { add(&p->item); }
static __attribute__((noinline)) void wrong(struct inner *p) { p->count++; }
void mismatch(struct owner *p) { wrong((struct inner *)&p->end); }
struct unrelated { unsigned value, part, other; unsigned *pointer; };
void update(struct owner *p, unsigned *q) {
    p->value = 3;
    *(unsigned char *)&p->part = 4;
    p->pointer = q;
}
void foreign(struct unrelated *p) { p->other = 5; }
void variable(struct owner *p, unsigned i) { p[i].other = 6; }
""")
    ir, image, bound = (tmp_path / name for name in ('requests.bc', 'requests.o', 'bound.ll'))
    common = ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', source]
    subprocess.run([*common, '-emit-llvm', '-o', ir], check=True)
    subprocess.run([*common, '-o', image], check=True)
    plugin = toolchain.path('btf-types.so')
    passes = 'ebpfos-btf-write-requests<storage>'
    subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin), f'-passes={passes},{passes},verify',
                    ir, '-S', '-o', bound], env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, check=True)
    emitted = bound.read_text()
    typed = [line for line in emitted.splitlines()
             if line.startswith('define ') and '"ebpfos.typed.object"' in line]
    assert len(typed) == 1 and '@update(' in typed[0]
    assert emitted.count('component.write/') == 2
    assert 'component.write/storage/item.count"' in emitted
    assert 'component.write/storage/value"' in emitted
    subprocess.run(['llvm-diff-18', ir, bound], check=True)


def test_entry_record_writes(tmp_path):
    source = tmp_path / 'entry.c'
    source.write_text(r"""
struct span { unsigned char lead, bytes[7]; } span;
struct times { unsigned long start, partial, published, other; };
struct list_head { struct list_head *next, *prev; };
struct task { unsigned long pad; struct times times; struct list_head node; void *foreign; } current;
__attribute__((section("component/select"))) void select(
        struct task *p __attribute__((btf_decl_tag("arg:trusted"))), unsigned long now) {
    p->times.start = now;
    p->node.prev = p->node.next;
    *(struct list_head *volatile *)&p->node.next = &p->node;
    p->foreign = &p->node;
    *(unsigned *)&p->times.partial = now;
    *(volatile unsigned long *)&p->times.published = now;
}
__attribute__((section("component/helper"), btf_decl_tag("fn:sleepable")))
void helper(struct task *p, unsigned long now) {
    p->times.other = now;
}
__attribute__((section("component/claim"))) void different(void) {}
extern int inspect(const unsigned char *);
__attribute__((section("component/find_record")))
long find_record(const unsigned char *base, const unsigned char *end) {
    const unsigned char *p = base;
    while (p < end) {
        if (inspect(p)) return p - base;
        p += 16;
    }
    return -1;
}
__attribute__((section("component/scan")))
unsigned long scan(const unsigned char *p) {
    const unsigned char *end = p;
    while (*end) ++end;
    return end - p;
}
__attribute__((section("component/prefix")))
int prefix(const unsigned char *key, const unsigned char *text, unsigned long size) {
    const unsigned char *p = key;
    while (*p) ++p;
    unsigned long length = p - key;
    for (unsigned long left = length; left; --left) {
        unsigned char byte = *text++;
        if (byte != *key++) return size == 0;
        if (!byte) break;
    }
    return length == size;
}
__attribute__((section("component/sum_bytes")))
unsigned sum_bytes(const unsigned char *p) {
    const unsigned char *end = p;
    while (*end) ++end;
    unsigned sum = 0;
    for (unsigned left = end - p; left; --left)
        sum += *p++;
    return sum;
}
__attribute__((section("component/scan_needle")))
int scan_needle(const unsigned char *p, unsigned long size, unsigned char needle) {
    const unsigned char *end = p + size;
    if (p >= end) return 0;
    do {
        if (*p == needle) return 1;
        ++p;
    } while (p != end);
    return 0;
}
__attribute__((section("component/checksum")))
unsigned checksum(const unsigned char *p, const unsigned char *end) {
    unsigned sum = 0;
    do { sum += *p++; } while (p != end);
    return sum;
}
__attribute__((section("component/fallback")))
unsigned long fallback(const char *p) {
    const char *start = p ? p : "absent";
    const char *end = start;
    while (*end) ++end;
    return end - start;
}
__attribute__((section("component/find_byte")))
int find_byte(const unsigned char *p, unsigned char value) {
    for (int i = 0; i < 4; ++i)
        if (p[i] == value) return i;
    return -1;
}
__attribute__((section("component/poll_byte")))
int poll_byte(const volatile unsigned char *p, unsigned char value) {
    for (int i = 0; i < 4; ++i)
        if (p[i] == value) return i;
    return -1;
}
__attribute__((section("component/read_prefix")))
unsigned read_prefix(const unsigned char *p, unsigned n) {
    unsigned sum = 0;
    if (n > 4) n = 4;
    for (unsigned i = 0; i < n; ++i) sum += p[i];
    return sum;
}
__attribute__((section("component/dispatch")))
const unsigned char *dispatch(const unsigned char *p, const unsigned char **next) {
    const unsigned char *start = p;
    for (;;) {
        switch (*p) {
        case 9: case 32: ++p; continue;
        case 0: *next = p + 1; return p == start ? 0 : start;
        case 42: *next = p + 2 + p[1]; return start;
        default: *next = p + 3; return start;
        }
    }
}
""")
    ir, image, bound = (tmp_path / name for name in ('entry.bc', 'entry.o', 'bound.ll'))
    # Leave both loops intact without attaching an unroll-disable directive.
    flags = ['clang-18', '-target', 'bpf', '-O1', '-funroll-loops', '-mllvm',
             '-unroll-threshold=0', '-g', '-c', source]
    subprocess.run([*flags, '-emit-llvm', '-o', ir], check=True)
    subprocess.run([*flags, '-o', image], check=True)
    plugin = toolchain.path('btf-types.so')
    subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin),
                    '-passes=ebpfos-btf-write-requests<current>,verify', ir, '-S', '-o', bound],
                   env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, check=True)
    emitted = bound.read_text()
    assert emitted.count('component.write/') == 3
    for path in ('times.start', 'node.next', 'node.prev'):
        assert f'"component.write/current/{path}"' in emitted
    subprocess.run(['llvm-diff-18', ir, bound], check=True)

    # Only select matches a whole resident declaration. The component's own
    # tag, a resident parameter tag and a borrowed section name are insufficient.
    assert b'fn:sleepable\0' in image.read_bytes()
    native = tmp_path/'resident.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', '-x', 'c', '-', '-o', native],
                   text=True, check=True, input=r"""
struct task;
#define SLEEPABLE __attribute__((btf_decl_tag("fn:sleepable")))
SLEEPABLE void select(struct task *p, unsigned long now) {}
void helper(struct task *p SLEEPABLE, unsigned long now) {}
SLEEPABLE void claim(void) {}
""")
    for options, expected in [([], 'component/select'), (['--aot-pool-namespace=0'], 'component.s/select')]:
        obj = tmp_path/'selected.o'
        subprocess.run([toolchain.path('bpf-codegen'), '--type-btf='+str(native), *options,
                        ir, '-o', obj], check=True)
        sections = subprocess.check_output(['llvm-readelf-18', '-SW', obj], text=True)
        assert expected in sections
        assert 'component/helper' in sections and 'component/claim' in sections
        if options:
            find = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/find_record',
                                            obj], text=True)
            assert ' += 0x10' in find
            assert ' += r' not in find
            assert ' -= r' in find
        fallback = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/fallback', obj],
                                           text=True)
        checksum = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/checksum', obj],
                                           text=True)
        if not options:
            indexed = fallback
            counted = checksum
            continue
        assert fallback == indexed
        assert checksum == counted
        code = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/scan', obj],
                                       text=True)
        # Keep the byte load on the cursor and subtract the base on exit.
        assert code.count('*(u8 *)') == 1
        assert ' -= r' in code.split('goto -')[-1]
        prefix = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/prefix', obj],
                                         text=True)
        # Reusing the length as a loop bound must not turn the first scan
        # back into a variable offset from the original key.
        assert ' += r' not in prefix.split('goto -')[0]
        assert prefix.count('*(u8 *)') == 3
        narrow = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/sum_bytes', obj],
                                         text=True)
        assert ' += r' not in narrow.split('goto -')[0]
        assert narrow.count('*(u8 *)') == 2
        for name in ('find_byte', 'poll_byte', 'read_prefix'):
            scan = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/'+name, obj],
                                           text=True)
            expanded = bool(options) and name != 'poll_byte'
            assert scan.count('*(u8 *)') == (4 if expanded else 1)
            if expanded:
                # A mismatch or a short prefix must still stop further reads.
                loads = scan.split('*(u8 *)')
                assert all('if ' in gap for gap in loads[1:-1])
                if name == 'read_prefix':
                    assert 'if ' in loads[0]
        search = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/scan_needle', obj],
                                         text=True)
        # Preserve the advancing pointer and the original end comparison.
        assert '*(u8 *)' in search and 'goto -' in search
        assert ' != r' in search and ' += -0x1' not in search
        dispatch = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/dispatch', obj],
                                           text=True)
        # No variable index in the scan. The exit still reads the length byte.
        assert ' += r' not in dispatch.split('goto -')[0]
        assert dispatch.count('*(u8 *)') == 2
    # The seven-byte field starts at offset one. Keep aligned stack
    # accesses in either direction and preserve volatile source transfers.
    fixture = tmp_path/'copies.ll'
    fixture.write_text('declare void @llvm.memcpy.p0.p0.i64(ptr,ptr,i64,i1 immarg)\n' + ''.join(
        f'''define void @{name}(ptr "test.record"="span" %p, ptr %q) {{
            %slot = alloca [8 x i8], align 8
            call void @llvm.memcpy.p0.p0.i64(ptr %{dest}, ptr %{src}, i64 8, i1 {volatile})
            ret void
        }}\n''' for name, dest, src, volatile in [
            ('read', 'slot', 'p', 'false'), ('write', 'p', 'slot', 'false'),
            ('external', 'q', 'p', 'false'), ('unchanged', 'slot', 'p', 'true')]))
    copies = tmp_path/'copies.bc'
    subprocess.run([toolchain.path('test-idioms-test_typed_memory_fields'), fixture, image, copies],
                   check=True)
    lowered = subprocess.check_output(['llvm-dis-18', copies, '-o', '-'], text=True)
    for name, widths in [('read', [8, 8, 16, 32]), ('write', [8, 8, 16, 32]),
                         ('external', [8, 32, 16, 8])]:
        body = lowered.split('define void @'+name+'(', 1)[1].split('}', 1)[0]
        for op in ('load', 'store'):
            assert [int(line.split('volatile i')[1].split(',')[0].split()[0])
                    for line in body.splitlines() if op+' volatile' in line] == widths
    assert lowered.count('call void @llvm.memcpy.') == 1

    # A backwards search that returns its index can reintroduce a running
    # integer offset into the preceding length scan.
    search = tmp_path/'reverse.ll'
    search.write_text("""
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
define i64 @reverse(ptr %base) section "component/reverse" {
entry:
  br label %scan
scan:
  %cursor = phi ptr [ %base, %entry ], [ %next, %scan ]
  %byte = load i8, ptr %cursor
  %nul = icmp eq i8 %byte, 0
  %next = getelementptr i8, ptr %cursor, i64 1
  br i1 %nul, label %end, label %scan
end:
  %p = ptrtoint ptr %cursor to i64
  %q = ptrtoint ptr %base to i64
  %length = sub i64 %p, %q
  %n = trunc i64 %length to i32
  %last = add i32 %n, -2
  %ok = icmp sgt i32 %last, -1
  br i1 %ok, label %start, label %absent
start:
  %initial = zext nneg i32 %last to i64
  br label %search
search:
  %index = phi i64 [ %initial, %start ], [ %prev, %step ]
  %addr = getelementptr i8, ptr %base, i64 %index
  %c = load i8, ptr %addr
  %match = icmp eq i8 %c, 58
  br i1 %match, label %found, label %step
step:
  %prev = add nsw i64 %index, -1
  %more = icmp sgt i64 %index, 0
  br i1 %more, label %search, label %absent
found:
  %i = trunc i64 %index to i32
  %result = add i32 %i, 1
  %wide = sext i32 %result to i64
  ret i64 %wide
absent:
  ret i64 %length
}
""")
    subprocess.run([toolchain.path('bpf-codegen'), '--type-btf='+str(native),
                    '-mcpu=v4', '--aot-pool-namespace=0', search, '-o', obj], check=True)
    reverse = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/reverse', obj],
                                      text=True)
    assert ' += r' not in reverse.split('goto -')[0]
    assert ' -= r' in reverse
    # Keep the two-block loop from the inlined string comparison intact.
    compare = tmp_path/'compare.ll'
    compare.write_text("""
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
define ptr @compare(ptr %first, ptr %key) section "component/compare" {
entry:
  br label %record
record:
  %node = phi ptr [ %first, %entry ], [ %link, %different ]
  %field = getelementptr i8, ptr %node, i64 8
  br label %loop
loop:
  %p = phi ptr [ %field, %record ], [ %next, %step ]
  %q = phi ptr [ %key, %record ], [ %other, %step ]
  %x = load i8, ptr %p
  %y = load i8, ptr %q
  %same = icmp eq i8 %x, %y
  br i1 %same, label %step, label %different
step:
  %next = getelementptr i8, ptr %p, i64 1
  %other = getelementptr i8, ptr %q, i64 1
  %end = icmp eq i8 %x, 0
  br i1 %end, label %done, label %loop
different:
  %link = load ptr, ptr %node
  %more = icmp ne ptr %link, null
  br i1 %more, label %record, label %missing
missing:
  ret ptr null
done:
  ret ptr %node
}
""")
    subprocess.run([toolchain.path('bpf-codegen'), '--type-btf='+str(native),
                    '-mcpu=v4', '--aot-pool-namespace=0', compare, '-o', obj], check=True)
    code = subprocess.check_output(['llvm-objdump-18', '-d', '-j', 'component/compare', obj],
                                   text=True)
    assert code.count('*(u8 *)') == 2
    assert ' += r' not in code
    assert code.count(' += 0x1') == 2


def test_selected_cpu_reset_requests(tmp_path):
    # A unique caller selects the area. Only the actual writer requests
    # a reset or a computed, non-atomic scalar update.
    source = tmp_path / 'reset.c'
    source.write_text(r"""
struct counters { unsigned long hits, misses, drops, waits, sum, avg, shared; struct counters *first, *last; };
struct owner { unsigned long pad; struct counters stat; };
struct __percpu_layout { unsigned long pad; struct counters stat; struct counters *active, *wrong; };
#ifdef IMAGE
struct __percpu_layout __percpu_area __attribute__((section(".data..percpu")));
#else
extern struct __percpu_layout __percpu_area __attribute__((section(".ksyms")));
#endif
extern struct __percpu_layout other_area __attribute__((section(".ksyms")));
static void *(*bpf_per_cpu_ptr)(const void *, unsigned) = (void *)153;
#define GLOBAL __attribute__((noinline))
__attribute__((section("component/choose"))) void choose(
        struct owner *p __attribute__((btf_decl_tag("arg:trusted"))), unsigned cpu) {
    struct __percpu_layout *area = bpf_per_cpu_ptr(&__percpu_area, cpu);
    if (area) {
        area->active = &p->stat;
        area->wrong = (struct counters *)p;
    }
}
GLOBAL void reset(struct counters *c) {
    c->misses = 0;
    *(volatile unsigned long *)&c->avg = c->sum >> 1;
    __atomic_store_n(&c->shared, c->sum, __ATOMIC_RELAXED);
}
GLOBAL void count(struct counters *c) { c->hits = 1; }
GLOBAL void reset_twice(struct counters *c) { c->drops = 0; }
GLOBAL void reset_other(struct counters *c) { c->waits = 0; }
static GLOBAL void child(struct counters *c) { c->sum += c->hits; }
static GLOBAL void shifted(struct counters *c) { c->drops += c->hits; }
static GLOBAL void advance(struct counters *c) { c->first = c->last; }
static GLOBAL void replace(struct counters *c) {
    struct counters **slot = c->first ? &c->first->last : &c->last;
    *(struct counters *volatile *)slot = c;
}
static GLOBAL void misplaced(struct counters *c) { c->first = c; }
static GLOBAL void forward(struct counters *c) {
    child(c);
    shifted((struct counters *)((char *)c + sizeof(long)));
}
GLOBAL void clear(unsigned cpu) {
    struct __percpu_layout *area = bpf_per_cpu_ptr(&__percpu_area, cpu);
    if (area) {
        advance(&area->stat);
        replace(&area->stat);
        misplaced((struct counters *)((char *)&area->stat + sizeof(long)));
        forward(&area->stat); reset(&area->stat); count(&area->stat); reset_twice(&area->stat);
    }
}
GLOBAL void again(unsigned cpu) {
    struct __percpu_layout *area = bpf_per_cpu_ptr(&__percpu_area, cpu);
    if (area) reset_twice(&area->stat);
}
GLOBAL void foreign(unsigned cpu) {
    struct __percpu_layout *area = bpf_per_cpu_ptr(&other_area, cpu);
    if (area) reset_other(&area->stat);
}
""")
    ir, rooted, native, image, bound = (tmp_path / name for name in
                                        ('reset.ll', 'rooted.ll', 'native.o', 'native.btf', 'bound.ll'))
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-S', '-emit-llvm', source, '-o', ir], check=True)
    # pahole sizes the per-CPU DATASEC as the kernel image does.
    subprocess.run(['clang-18', '-O1', '-g', '-c', '-DIMAGE', source, '-o', native], check=True)
    subprocess.run(['pahole', '--btf_encode_detached=' + str(image), native], check=True)
    # Mark the declaration as the area root, as image linking does.
    text = ir.read_text()
    declaration = next(line for line in text.splitlines() if line.startswith('@__percpu_area = '))
    assert 'section ".ksyms"' in declaration
    rooted.write_text(text.replace(declaration, declaration + ', !ebpfos.percpu.area.root !9999') +
                      '!9999 = !{i32 96}\n')
    plugin = toolchain.path('btf-types.so')
    passes = 'ebpfos-btf-write-requests<__percpu_area>'
    subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin), f'-passes={passes},{passes},verify',
                    rooted, '-S', '-o', bound], env={**os.environ, 'EBPFOS_TYPE_BTF': str(image)}, check=True)
    emitted = bound.read_text()
    # No atomic, nonzero immediate, multiple callers or foreign area.
    assert emitted.count('component.write/') == 6
    assert '"component.write/__percpu_area/active"' in emitted
    for field in ('misses', 'sum', 'avg', 'first', 'last'):
        assert f'"component.write/__percpu_area/stat.{field}"' in emitted
    assert '"ebpfos.typed.object"' not in emitted
    assert emitted.count('arg:trusted') == rooted.read_text().count('arg:trusted')
    subprocess.run(['llvm-diff-18', rooted, bound], check=True)


def test_record_field_after_choice(tmp_path):
    source = tmp_path / 'choice.c'
    source.write_text(r'''
struct record { unsigned tag, value; unsigned *ptr; };
unsigned pick(struct record *a, struct record *b, int which) {
    return (which ? a : b)->value;
}
extern struct record *fallback(void);
unsigned guarded(struct record *a) {
    struct record *p = a ? a : fallback();
    return p ? p->value : 0;
}
unsigned pick_pointer(struct record *a, struct record *b, int which) {
    struct record *p = which ? a : b;
    unsigned *q = p ? p->ptr : 0;
    return q ? *q : 0;
}
unsigned fallback_pointer(struct record *a) {
    struct record *p = a ? a : fallback();
    return p && p->ptr ? *p->ptr : 0;
}
unsigned *scalar_bits(struct record *a, struct record *b, int which) {
    unsigned *bits;
    __builtin_memcpy(&bits, (which ? a : b), sizeof(bits));
    return bits;
}
unsigned indexed(struct record *a, struct record *b, int i) {
    return (i ? a : b)[i].value;
}
unsigned long pointer_bits(struct record *a, struct record *b, int which) {
    unsigned long bits;
    __builtin_memcpy(&bits, &(which ? a : b)->ptr, sizeof(bits));
    return bits;
}
unsigned advance(struct record *p) {
    while (p->value) ++p;
    return p->tag;
}
''')
    ir, image, bound = (tmp_path / name for name in ('choice.bc', 'choice.o', 'bound.ll'))
    common = ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', source]
    subprocess.run([*common, '-emit-llvm', '-o', ir], check=True)
    subprocess.run([*common, '-o', image], check=True)
    # Check each origin independently. Neither direction of a pointer/integer
    # reinterpretation nor a changing field offset describes a record read.
    expected = [('pick', 2), ('guarded', 1), ('pick_pointer', 2),
                ('fallback_pointer', 1), ('scalar_bits', 0), ('indexed', 0),
                ('pointer_bits', 0), ('advance', 0)]
    emitted = _check_read_descriptions(ir, image, bound, expected)
    assert 'phi ptr' in emitted and 'select i1' in emitted


def test_record_address_guards(tmp_path):
    source = tmp_path / 'guards.c'
    source.write_text(r'''
struct record { unsigned value; unsigned *ptr; };
unsigned direct(struct record *p) {
    return (unsigned long)p ? p->value : 0;
}
unsigned checked(struct record *a, struct record *b, int which) {
    struct record *p = which ? a : b;
    unsigned long word = (unsigned long)p;
    if (word == 0 || !p->ptr) return 0;
    return word != 0 ? *p->ptr : 0;
}
unsigned mixed(struct record *a, struct record *b, int which) {
    struct record *p = which ? a : b;
    unsigned long word = (unsigned long)p;
    return word && word != 1 ? p->value : 0;
}
struct scalar { unsigned value; };
unsigned store(struct scalar *p) {
    if ((unsigned long)p) p->value = 1;
    return 0;
}
unsigned narrow(struct record *p) {
    return (unsigned)(unsigned long)p ? p->value : 0;
}
''')
    # Keep the address words that ordinary optimization folds to pointer tests.
    raw, ir, image, bound = (tmp_path / n for n in ('raw.bc', 'guards.bc', 'guards.o', 'bound.ll'))
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-Xclang', '-disable-llvm-passes',
                    '-emit-llvm', '-c', source, '-o', raw], check=True)
    subprocess.run(['opt-18', '-passes=mem2reg,verify', raw, '-o', ir], check=True)
    subprocess.run(['llc-18', '-filetype=obj', ir, '-o', image], check=True)
    expected = [('direct', 1), ('checked', 2), ('mixed', 0), ('narrow', 0), ('store', 0)]
    emitted = _check_read_descriptions(ir, image, bound, expected)
    assert 'phi ptr' in emitted and 'ptrtoint ptr' in emitted


def test_record_readers(tmp_path):
    source=tmp_path/'source.c';source.write_text(SOURCE);bc=tmp_path/'source.bc';obj=tmp_path/'source.o'
    common=['clang-18','-target','bpf','-O1','-g','-fno-inline','-fno-delete-null-pointer-checks']
    subprocess.run([*common,'-emit-llvm','-c',source,'-o',bc],check=True)
    subprocess.run([*common,'-c',source,'-o',obj],check=True)
    emitter=toolchain.path('test-whole_kernel-test_record_readers')
    run=subprocess.run([emitter,bc,obj],capture_output=True,text=True,check=True)
    assert set(run.stdout.splitlines())=={'scalar,1,arg:untrusted','pointer,1,arg:untrusted',
        'nullable,1,arg:untrusted','forward,1,arg:untrusted','explicit_role,1,arg:trusted'}
    # Declaration effects require both read-only and no-capture promises.
    text=tmp_path/'calls.ll';subprocess.run(['llvm-dis-18',bc,'-o',text],check=True)
    ir=text.read_text().replace('@unknown(ptr noundef', '@unknown(ptr nocapture noundef').replace('@external_reader(ptr noundef', '@external_reader(ptr nocapture readonly noundef')
    text.write_text(ir)
    run=subprocess.run([emitter,text,obj],capture_output=True,text=True,check=True)
    assert 'unknown_nocapture,1,arg:untrusted' not in run.stdout
    assert 'declared_reader,1,arg:untrusted' in run.stdout
    assert 'user_role,1,arg:untrusted' not in run.stdout
    # An identically named shorter native record cannot supply a source layout.
    source.write_text('struct object {unsigned field;};unsigned keep(struct object *p) {return p->field;}')
    subprocess.run([*common,'-c',source,'-o',obj],check=True)
    run=subprocess.run([emitter,bc,obj],capture_output=True,text=True,check=True)
    assert run.stdout.splitlines()==['explicit_role,1,arg:trusted']
    # The production driver must retain the same source type for renamed
    # helpers, independent of a native function with the same spelling.
    native=tmp_path/'native.c';native.write_text('struct object {unsigned field;const unsigned *pointer;};unsigned keep(struct object *p) {return p->field;}')
    subprocess.run([*common,'-c',native,'-o',obj],check=True)
    ll=tmp_path/'renamed.ll'
    subprocess.run(['llvm-dis-18',bc,'-o',ll],check=True)
    ll.write_text(ll.read_text().replace('@scalar(', '@scalar.clone('))
    driver=toolchain.path('test-whole_kernel-batch_driver');out=tmp_path/'driver.bc'
    subprocess.run([driver,'--input',ll,'--entry','scalar.clone','--trusted-entry','--btf',obj,'--out',out],check=True)
    emitted=tmp_path/'emitted.ll';subprocess.run(['llvm-dis-18',out,'-o',emitted],check=True)
    assert 'arg:untrusted' in emitted.read_text()

    # Actual source packaging carries BTF in the shared compiler environment,
    # without an explicit --btf option on the trusted reachability driver.
    prepared=compile_trusted([dict(ir=str(ll),function='scalar.clone',target='scalar.clone',tier='auto')],
        tmp_path/'production',driver=driver,codegen='llc-18',
        environment={'EBPFOS_TYPE_BTF':str(obj)})
    command=__import__('json').loads((tmp_path/'production/component-0.driver.json').read_text())
    assert '--btf' not in command
    emitted=subprocess.check_output(['llvm-dis-18',tmp_path/'production/component-0.load.bc','-o','-'],text=True)
    assert 'arg:untrusted' in emitted
    assert prepared[0]['tier']=='auto'

    # The census path restores debug layouts after lowering too. Its final
    # object must retain the same nominal input, including a renamed helper
    # absent from Native's function inventory.
    import json
    from pathlib import Path
    from tools.aot.census import prepare as prepare_census
    # Census reads an x86 relocatable Native object. Reuse the same C/BTF
    # fixture rather than passing its BPF object as a Native ELF.
    native_object, native_btf = tmp_path/'native-x86.o', tmp_path/'fixture-types.btf'
    transport = tmp_path/'census-types.o'
    census_source = tmp_path/'census-source.c'
    census_source.write_text(SOURCE)
    subprocess.run(['clang-18', '-O1', '-g', '-c', census_source, '-o', native_object], check=True)
    subprocess.run([*common, '-c', census_source, '-o', transport], check=True)
    subprocess.run(['llvm-objcopy-18', '--dump-section', '.BTF='+str(native_btf), transport], check=True)
    subprocess.run(['llvm-objcopy-18', '--add-section', '.BTF='+str(native_btf), native_object], check=True)
    compiled = tmp_path/'census-units'
    (compiled/'0').mkdir(parents=True)
    subprocess.run(['llvm-as-18', ll, '-o', compiled/'0/lowered.bc'], check=True)
    (compiled/'compilation.json').write_text(json.dumps([
        dict(id='0', function='scalar.clone', stage='compiled')]))
    census = tmp_path/'census-prepared'
    prepare_census(compiled, native_object, census, toolchain.path('census-unit'),
                   toolchain.path('bpf-codegen'), selection={'scalar.clone'},
                   object_arguments=toolchain.path('btf-types.so'))
    packaged = subprocess.check_output(['llvm-dis-18', census/'0/load.bc', '-o', '-'], text=True)
    assert 'arg:untrusted' in packaged
    nominal = next(line for line in packaged.splitlines()
                   if line.startswith('define ') and '@scalar.clone(' in line)
    assert '"ebpfos.inferred.read.object"' in nominal, nominal
    entry, = json.loads((census/'entries.json').read_text())
    assert entry['program'] == 'scalar.clone' and entry['tier'] == 'auto'
    assert b'arg:untrusted' in Path(entry['object']).read_bytes()
    subprocess.run(['llvm-diff-18', compiled/'0/lowered.bc', census/'0/load.bc',
                    'scalar.clone'], check=True)

    # A constant switch selector can also index the caller's record. Keep
    # the public body for other callers and specialize just the literal call.
    selector, selector_ir, selector_obj = (tmp_path/name for name in ('selector.c', 'selector.ll', 'selector.o'))
    selector.write_text("""
struct record { volatile unsigned value[16]; };
__attribute__((section(".text"), noinline))
unsigned choose(struct record *p, unsigned i) {
    unsigned v = p->value[i];
    switch (i) {
    case 0: {
        volatile unsigned saved = v;
        return saved + p->value[2];
    }
    case 3: return v - p->value[4];
    case 7: return v ^ p->value[9];
    default: return v;
    }
}
__attribute__((section("component/entry")))
unsigned entry(struct record *p, unsigned i) { return choose(p, SELECTOR); }
""")
    def selector_code(value, *, aot=True):
        options = ['--aot-pool-namespace=0'] if aot else []
        body = subprocess.check_output([*common, '-DSELECTOR='+value, '-S', '-emit-llvm',
                                        selector, '-o', '-'], text=True)
        selector_ir.write_text(body.replace('i32 @choose(', 'fastcc i32 @choose('))
        subprocess.run([toolchain.path('bpf-codegen'), *options, '-stack-size-section',
                        selector_ir, '-o', selector_obj], check=True)
        symbols = subprocess.check_output(['llvm-readelf-18', '-sW', selector_obj], text=True)
        assert any('GLOBAL' in line and line.endswith(' choose') for line in symbols.splitlines())
        copies = [line.split()[-1] for line in symbols.splitlines()
                  if 'FUNC' in line and 'LOCAL' in line and '__ebpfos_constant_args_choose' in line]
        if not copies:
            return None
        copy, = copies
        return subprocess.check_output(['llvm-objdump-18', '-d', '--no-print-imm-hex',
                                        '--disassemble-symbols='+copy, selector_obj], text=True)

    assert selector_code('3', aot=False) is None
    assert selector_code('i') is None
    code = selector_code('3')
    assert ' + 12)' in code and ' + 16)' in code and code.count('*(u32 *)') == 2
    # Only the unselected arm needs storage for the volatile local.
    frames = subprocess.check_output(['llvm-readelf-18', '--stack-sizes', selector_obj], text=True)
    sizes = {name: int(size) for size, name in (line.split() for line in frames.splitlines()
                                               if line.strip() and line.strip()[0].isdigit())}
    assert sizes['choose'] > 0
    assert [size for name, size in sizes.items() if name.startswith('__ebpfos_constant_args_')] == [0]

    selector.write_text("""
struct record { volatile unsigned value[16]; };
__attribute__((section(".text"), noinline))
unsigned choose(struct record *p, unsigned i, unsigned flags) {
    if (flags & 2) p->value[i] = 42;
    return p->value[0];
}
__attribute__((section("component/entry")))
unsigned entry(struct record *p, unsigned i, unsigned flags) {
    return choose(p, i, SELECTOR);
}
""")
    assert selector_code('flags') is None
    assert selector_code('6') is None

    # A masked subscript resolves both the guard and the field address.
    selector.write_text("""
struct record { volatile unsigned value[16]; };
__attribute__((section(".text"), noinline))
unsigned choose(struct record *p, unsigned long i) {
    if (i & 2) p->value[i] = 42;
    return p->value[0];
}
__attribute__((section("component/entry")))
unsigned entry(struct record *p, unsigned long i) { return choose(p, SELECTOR); }
""")
    assert selector_code('i') is None
    for value in ('4', '6'):
        code = selector_code(value)
        assert 'if ' not in code and code.count('*(u32 *)') == (2 if value == '6' else 1)
        assert (' + 24)' in code) == (value == '6')

    # Repeated direct calls with matching literals share one copy; a differing
    # literal keeps the original definition only.
    selector.write_text("""
struct record { volatile unsigned value[16]; };
__attribute__((section(".text"), noinline))
unsigned choose(struct record *p, unsigned i, unsigned flags) {
    if (flags & 2) p->value[i] = 42;
    return p->value[0];
}
__attribute__((section("component/entry")))
unsigned entry(struct record *p, unsigned i, unsigned flags) {
    return choose(p, i, 4) + choose(p, i + 1, 4);
}
""")
    assert selector_code('4') is None

    # Only a definitive immutable integer array global stays visible in the
    # callee; dynamic and mutable pointer inputs keep their own calls.
    selector.write_text("""
static const unsigned char table[] = {11, 22, 33, 44};
static const unsigned char other[] = {22, 33, 44, 55};
unsigned char writable[] = {11, 22, 33, 44};
__attribute__((section(".text"), noinline))
unsigned choose(const unsigned char *s, unsigned i) { return s[i & 3]; }
__attribute__((section("component/entry")))
unsigned entry(const unsigned char *p, unsigned i) { return choose(SELECTOR, i); }
""")
    assert selector_code('p') is None
    assert selector_code('writable') is None
    assert selector_code('table', aot=False) is None
    assert '*(u8 *)' in selector_code('table')
    selector.write_text("""
static const unsigned char table[] = {11, 22, 33, 44};
__attribute__((section(".text"), noinline))
unsigned choose(const unsigned char *s, unsigned i) { return s[i & 3]; }
__attribute__((section("component/entry")))
unsigned entry(const unsigned char *p, unsigned i) { return choose(table, i) + choose(table, i + 1); }
""")
    assert '*(u8 *)' in selector_code('other')

    # A cast of a loaded header belongs to that pointer's later verification,
    # rather than erasing the enclosing iterator's matched input type.
    cast_source=tmp_path/'cast.c'
    cast_source.write_text('struct header {unsigned kind;};\n'
        'struct event {struct header header; unsigned value;};\n'
        'struct iterator {struct header *entry; unsigned count;};\n'
        'extern void touch(struct iterator *);\n'
        'unsigned field_cast(struct iterator *p) {touch(p);return ((struct event *)p->entry)->value;}\n'
        'void direct_write(struct iterator *p) {p->count=7;}\n')
    cast_ir=tmp_path/'cast.bc';cast_image=tmp_path/'cast.o';bound=tmp_path/'cast-bound.bc'
    subprocess.run([*common,'-emit-llvm','-c',cast_source,'-o',cast_ir],check=True)
    subprocess.run([*common,'-c',cast_source,'-o',cast_image],check=True)
    plugin=toolchain.path('test-btf_type_pass-plugin')
    import os
    def infer(image, stage='ebpfos-btf-native-object-arguments'):
        subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),
                        '-passes='+stage+',verify',cast_ir,'-o',bound],
                       env={**os.environ,'EBPFOS_TYPE_BTF':str(image)},check=True)
        return subprocess.check_output(['llvm-dis-18',bound,'-o','-'],text=True)
    emitted=infer(cast_image)
    declaration=next(line for line in emitted.splitlines() if line.startswith('define ') and '@field_cast(' in line)
    assert '"ebpfos.inferred.read.object"' in declaration,emitted
    assert 'arg:untrusted' in emitted
    writer=next(line for line in emitted.splitlines() if line.startswith('define ') and '@direct_write(' in line)
    assert '"ebpfos.inferred.read.object"' not in writer,writer
    subprocess.run(['llvm-diff-18',cast_ir,bound,'field_cast'],check=True)
    # A mismatched enclosing record still supplies no nominal input profile.
    cast_source.write_text('struct iterator {unsigned count;};\n'
                          'unsigned field_cast(struct iterator *p) {return p->count;}\n')
    subprocess.run([*common,'-c',cast_source,'-o',cast_image],check=True)
    emitted=infer(cast_image)
    declaration=next(line for line in emitted.splitlines() if line.startswith('define ') and '@field_cast(' in line)
    assert '"ebpfos.inferred.read.object"' not in declaration,declaration

    # A one-register value argument keeps its logical record in BTF.
    # Check both pointer positions and a same-size, different record.
    pair = '''struct object { unsigned value; unsigned *ptr; };
struct key { unsigned index; };
extern unsigned lookup(struct object *, unsigned);
unsigned first(struct object *p, struct key k) {return lookup(p, k.index);}
unsigned last(struct key k, struct object *p) {return lookup(p, k.index);}
struct key result(struct object *p) {return (struct key){lookup(p, 0)};}
'''
    cast_source.write_text(pair)
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', cast_source, '-o', cast_ir], check=True)
    for member in ('index', 'other'):
        cast_source.write_text(pair.replace('index', member))
        subprocess.run(['clang-18', '-O1', '-g', '-c', cast_source, '-o', cast_image], check=True)
        subprocess.run(['pahole', '-J', cast_image], check=True)
        emitted = infer(cast_image, 'ebpfos-btf-native-object-descriptions')
        for name in ('first', 'last', 'result'):
            definition = next(line for line in emitted.splitlines()
                              if line.startswith('define ') and '@'+name+'(' in line)
            assert ('"ebpfos.inferred.read.object"' in definition) == (member == 'index'), definition
            subprocess.run(['llvm-diff-18', cast_ir, bound, name], check=True)
        assert 'arg:trusted' not in emitted
