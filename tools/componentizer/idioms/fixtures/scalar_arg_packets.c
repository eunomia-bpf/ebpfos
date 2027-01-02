// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Argument-ABI control: mixed scalar widths, with every tail value observable.
typedef unsigned long long u64;
struct input { u64 argument[5], result; };
#ifdef FIXED_ARRAY_CONTROL
static volatile unsigned cache_a[64], cache_b[64];
static volatile u64 slots[10];
__attribute__((noinline)) void v_array_configure(u64 seed) {
#pragma clang loop unroll(full)
  for (unsigned i = 0; i < 64; ++i) {
    cache_a[i] = (unsigned)(seed ^ (i * 65537ULL));
    cache_b[i] = (unsigned)((seed >> 32) ^ (i * 257ULL));
  }
#pragma clang loop unroll(full)
  for (unsigned i = 0; i < 10; ++i) slots[i] = seed ^ (i * 8191ULL);
}
__attribute__((noinline)) unsigned v_array_cache(int index, _Bool which, unsigned salt) {
  volatile unsigned *cell = which ? &cache_a[index] : &cache_b[index];
  unsigned previous = *cell;
  *cell = previous ^ salt;
  return previous;
}
__attribute__((noinline)) void v_array_install(int index, u64 value) { slots[index] = value; }
__attribute__((noinline)) u64 v_array_read(int index) { return slots[index]; }
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  v_array_configure(p->argument[2]);
  unsigned cache = p->argument[0] & 63;
  unsigned slot = p->argument[1] % 10;
  p->result = v_array_cache(cache, p->argument[3] & 1, (unsigned)p->argument[4]);
  v_array_install(slot, p->result ^ p->argument[2]);
  p->argument[3] = v_array_cache(cache, p->argument[3] & 1, (unsigned)p->argument[1]);
  p->argument[4] = v_array_read(slot);
  return 0;
}
#elif defined(EMPTY_RECORD_CONTROL)
// Clang omits this source input from the public machine signature. Every
// surviving input has a whole-value debug binding, including the C bool.
struct empty_record {};
static volatile u64 empty_cells[4];
__attribute__((noinline)) void v_empty_configure(u64 a, u64 b, u64 c, u64 d) {
  empty_cells[0] = a; empty_cells[1] = b;
  empty_cells[2] = c; empty_cells[3] = d;
}
__attribute__((noinline)) u64 v_empty_arguments(const volatile u64 *a,
    const volatile u64 *b, const volatile u64 *c, const volatile u64 *d,
    u64 left, u64 right, struct empty_record unused, _Bool choose) {
  if (!a || !b || !c || !d) return left ^ right;
  u64 x = *a ^ (*b + left);
  u64 y = *c + (*d ^ right);
  return choose ? x + y : x ^ y;
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  v_empty_configure(p->argument[0], p->argument[1], p->argument[2], p->argument[4]);
  p->result = v_empty_arguments(&empty_cells[0], &empty_cells[1],
      &empty_cells[2], &empty_cells[3], p->argument[0] ^ p->argument[2],
      p->argument[1] + p->argument[4], (struct empty_record){}, p->argument[3] & 1);
  p->argument[3] = v_empty_arguments(&empty_cells[3], &empty_cells[2],
      &empty_cells[1], &empty_cells[0], p->argument[4], p->argument[2],
      (struct empty_record){}, !(p->argument[3] & 1));
  p->argument[4] = v_empty_arguments(0, 0, 0, 0, p->argument[0], p->argument[1],
      (struct empty_record){}, 0);
  return 0;
}
#elif defined(CODE_POINTER_CONTROL)
typedef u64 word;
typedef void (*code_pointer)(void);
#ifdef CODE_POINTER_WORD_CONTROL
typedef word code_argument;
#define CODE_ARGUMENT(value) (value)
#else
typedef code_pointer code_argument;
#define CODE_ARGUMENT(value) ((code_pointer)(value))
#endif
static code_pointer code_saved;
static word code_accumulator;
#ifdef CODE_POINTER_FORWARD_CONTROL
static volatile word code_effects;
__attribute__((noinline)) void code_configure(word seed) {
  code_saved = 0; code_accumulator = seed; code_effects = 0;
}
#endif
__attribute__((noinline)) word code_produce(word seed) {
#ifdef CODE_POINTER_FORWARD_CONTROL
  code_effects++;
#endif
  return (seed & 15) ? (seed | 1) : 0;
}
__attribute__((noinline)) void code_store(code_argument value, word salt) {
  code_pointer pointer = (code_pointer)value;
  code_pointer previous = code_saved;
  code_saved = pointer;
  code_accumulator = (code_accumulator ^ salt) + (previous == pointer ? 7 : 13);
}
#ifdef CODE_POINTER_FORWARD_CONTROL
__attribute__((noinline)) void code_relay(code_argument value, word salt) {
  code_effects++;
  code_store(value, salt);
}
__attribute__((noinline)) void code_forward(code_argument value, code_argument other,
    word salt, word choose) {
  code_relay(choose ? value : other, salt);
}
#define CODE_STORE(value, salt, other, choose) code_forward(value, other, salt, choose)
#else
#define CODE_STORE(value, salt, other, choose) code_store(value, salt)
#endif
__attribute__((noinline)) word code_observe(word salt) {
  return (word)code_saved ^ code_accumulator ^ salt
#ifdef CODE_POINTER_FORWARD_CONTROL
      ^ code_effects
#endif
      ;
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
#ifdef CODE_POINTER_FORWARD_CONTROL
  code_configure(p->argument[2]);
#else
  code_accumulator = p->argument[2];
#endif
  word a = code_produce(p->argument[0]);
  CODE_STORE(CODE_ARGUMENT(a), p->argument[1], CODE_ARGUMENT(0), p->argument[3] & 1);
  word b = code_produce(p->argument[1]);
  CODE_STORE(CODE_ARGUMENT(b), p->argument[0], CODE_ARGUMENT(a), p->argument[4] & 1);
  p->argument[3] = code_observe(0);
  p->argument[4] = code_observe(p->argument[2]);
  p->result = code_accumulator;
  return 0;
}
#elif defined(SCALAR_FRAGMENT_CONTROL)
struct fragment_view { const u64 *pointer; u64 bias; };
static volatile u64 fragment_state;
__attribute__((noinline)) u64 v_fragment_configure(u64 seed) {
  fragment_state = seed ^ 0x9e3779b97f4a7c15ULL;
  return fragment_state;
}
__attribute__((noinline)) u64 v_fragment_mix(u64 lead, u64 ignored,
    struct fragment_view view) {
  u64 value = view.pointer ? *view.pointer : 0;
  u64 result = value * 17 + view.bias * 31 + lead * 8191;
  fragment_state = (fragment_state ^ result) + lead;
  return result;
}
__attribute__((noinline)) u64 v_fragment_observe(void) { return fragment_state; }
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  u64 value = v_fragment_configure(p->argument[2]);
  struct fragment_view view = {&value, p->argument[1]};
  p->result = v_fragment_mix(p->argument[0], p->argument[4], view);
  view.pointer = 0; view.bias ^= p->argument[4];
  p->argument[3] = v_fragment_mix(p->argument[1], p->argument[3], view);
  p->argument[4] = v_fragment_observe();
  return 0;
}
#elif defined(SCALAR_REGISTER_RECORD_CONTROL)
typedef struct { u64 bits; } scalar_record;
typedef union { u64 bits; struct { unsigned low, high; } halves; } scalar_union;
typedef struct { u64 enabled:9, mode:7, page:48; } scalar_fields;
static volatile u64 record_state;
__attribute__((noinline)) void v_register_configure(u64 seed) { record_state = seed; }
__attribute__((noinline)) u64 v_register_mix(scalar_record protection,
    scalar_union value, scalar_fields fields, u64 salt) {
  u64 mixed = protection.bits ^ ((u64)value.halves.low * 17) ^
      ((u64)value.halves.high * 31) ^ fields.enabled ^ (fields.mode << 9) ^
      fields.page ^ salt;
  record_state = (record_state + mixed) ^ (salt * 65537);
  return mixed;
}
__attribute__((noinline)) u64 v_register_observe(void) { return record_state; }
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  v_register_configure(p->argument[2]);
  scalar_record protection = { p->argument[0] };
  scalar_union value = { .bits = p->argument[1] };
  scalar_fields fields = { .enabled = p->argument[2] & 511,
      .mode = (p->argument[1] >> 9) & 127, .page = p->argument[0] >> 16 };
  p->result = v_register_mix(protection, value, fields, p->argument[3]);
  p->argument[3] = v_register_observe();
  protection.bits ^= p->argument[4];
  value.bits ^= p->result;
  fields.enabled ^= p->argument[1] & 511;
  p->argument[4] = v_register_mix(protection, value, fields, p->argument[3]) ^
      v_register_observe();
  return 0;
}
#elif defined(SCALAR_RECORD_CONTROL)
typedef struct { u64 bits; } scalar_record;
typedef union { u64 bits; struct { unsigned low, high; } halves; } scalar_union;
typedef struct { u64 enabled:9, mode:7, page:48; } scalar_fields;
static volatile u64 allocation_cells[32];
static volatile u64 allocation_observed;
__attribute__((noinline)) void v_record_configure(u64 seed) {
#pragma clang loop unroll(full)
  for (unsigned i = 0; i < 32; ++i) allocation_cells[i] = seed ^ (i * 65537ULL);
  allocation_observed = seed;
}
__attribute__((noinline)) u64 v_record_mix(u64 a, u64 b, u64 c, u64 d,
    scalar_record protection, scalar_union value, scalar_fields fields) {
  return a ^ (b * 3) ^ (c * 5) ^ d ^ protection.bits ^ value.bits ^
      fields.enabled ^ (fields.mode << 9) ^ fields.page;
}
__attribute__((noinline)) u64 v_record_present(const void *value) {
  return value != (const void *)0;
}
// Each source-valid request below has at least eight available bytes. This
// static allocator control isolates argument transport, not heap ownership.
__attribute__((noinline, alloc_size(1))) static void *v_record_allocate(u64 size,
    u64 alignment, u64 start, u64 end, u64 flags, scalar_record protection, u64 salt) {
  allocation_observed ^= size ^ alignment ^ start ^ end ^ flags ^ protection.bits ^ salt;
  return (void *)&allocation_cells[(protection.bits ^ salt) & 7];
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  v_record_configure(p->argument[2]);
  scalar_record protection = { p->argument[0] };
  scalar_union value = { .bits = p->argument[1] };
  scalar_fields fields = { .enabled = p->argument[2] & 511,
      .mode = (p->argument[1] >> 9) & 127, .page = p->argument[0] >> 16 };
  p->result = v_record_mix(p->argument[0], p->argument[1], p->argument[2],
      p->argument[3], protection, value, fields);
  p->argument[3] = v_record_present(v_record_allocate(8 + ((p->argument[0] & 3) * 8),
      p->argument[1], p->argument[2], p->argument[3], p->argument[4],
      protection, p->result));
  p->argument[4] = v_record_mix(p->argument[4], p->argument[3], p->argument[2],
      p->result, protection, value, fields) ^ allocation_observed;
  return 0;
}
#elif defined(COMPOUND_BOUNDS_CONTROL)
static volatile u64 guarded_table[32][4];
__attribute__((noinline)) void v_guard_configure(u64 seed) {
#pragma clang loop unroll(full)
  for (unsigned i = 0; i < 32; ++i) {
#pragma clang loop unroll(full)
    for (unsigned j = 0; j < 4; ++j)
      guarded_table[i][j] = seed ^ (i * 65537ULL + j * 257ULL);
  }
}
__attribute__((noinline)) u64 v_guard_or(unsigned char row, unsigned char column) {
  if (row > 31 || column > 3) return ~0ULL;
  return guarded_table[row][column];
}
__attribute__((noinline)) u64 v_guard_and(unsigned char row, unsigned char column) {
  if (row < 32 && column < 4) return guarded_table[row][column] ^ 0x12345ULL;
  return 17;
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  v_guard_configure(p->argument[2]);
  p->result = v_guard_or((unsigned char)(p->argument[0] & 63),
                        (unsigned char)(p->argument[1] & 7));
  p->argument[3] = v_guard_and((unsigned char)(p->argument[1] & 63),
                             (unsigned char)(p->argument[4] & 7));
  p->argument[4] = v_guard_or((unsigned char)(p->argument[2] & 63),
                            (unsigned char)(p->argument[0] & 7));
  return 0;
}
#elif defined(ALIGNMENT_VIEW_CONTROL)
static unsigned char alignment_bytes[32] __attribute__((aligned(8)));
__attribute__((noinline)) void v_alignment_configure(u64 seed) {
#pragma clang loop unroll(full)
  for (unsigned i = 0; i < sizeof(alignment_bytes); ++i)
    alignment_bytes[i] = (unsigned char)((seed >> (i & 7)) + i * 17);
}
__attribute__((noinline))
const unsigned char *v_alignment_view(const void *input, unsigned selector) {
  const unsigned char *p = input;
  unsigned misalignment = (unsigned)(u64)p & 7;
  unsigned displacement = misalignment ? 8 - misalignment : 0;
  p += displacement;
  p += selector & 7;
  return *p ? p : 0;
}
__attribute__((noinline))
u64 v_alignment_distance(const void *view, const void *base) {
  return view ? (u64)view - (u64)base + 1 : 0;
}
__attribute__((noinline)) u64 v_alignment_observe(u64 start, unsigned selector) {
  const unsigned char *q = v_alignment_view(alignment_bytes + (start & 7), selector);
  return v_alignment_distance(q, alignment_bytes);
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  v_alignment_configure(p->argument[2]);
  p->result = v_alignment_observe(p->argument[0], (unsigned)p->argument[1]);
  p->argument[3] = v_alignment_observe(p->argument[1], (unsigned)p->argument[4]);
  p->argument[4] = v_alignment_observe(p->argument[2], (unsigned)p->argument[0]);
  return 0;
}
#elif defined(UNUSED_POINTER_CONTROL)
static volatile u64 unused_effect;
__attribute__((noinline))
u64 v_unused_produce(u64 seed) {
  unused_effect = (unused_effect + seed) ^ 0x923713;
  return seed | 1;
}
__attribute__((noinline))
u64 v_unused_consume(const void __attribute__((btf_type_tag("unused_kind"))) *ignored,
                     u64 seed) {
  unused_effect = unused_effect * 17 + seed;
  return seed ^ 0x752139;
}
__attribute__((noinline))
u64 v_unused_forward(const void __attribute__((btf_type_tag("unused_kind"))) *ignored,
                     u64 seed) {
  return v_unused_consume(ignored, seed + 23);
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  unused_effect = p->argument[2];
  p->argument[4] = v_unused_consume((void *)v_unused_produce(p->argument[0]),
                                  p->argument[1]);
  p->result = v_unused_forward((void *)v_unused_produce(p->argument[1]),
                               p->argument[0]);
  p->argument[3] = unused_effect;
  return 0;
}
#elif defined(INTEGER_RECORD_CONTROL)
struct format_value { unsigned char flags, base; short precision; int width; };
struct halves { unsigned short first, second; };
struct grouped_value { struct halves halves; int bias; };
__attribute__((noinline))
struct format_value v_record_update(struct format_value value, u64 bits) {
  value.flags ^= bits;
  value.base += bits >> 8;
  value.precision = (unsigned short)value.precision ^ (bits >> 16);
  value.width = (unsigned)value.width + (unsigned)(bits >> 32);
  return value;
}
__attribute__((noinline))
u64 v_record_observe(struct format_value value, struct grouped_value grouped) {
  return value.flags*17ULL + value.base*31ULL + (u64)value.precision*67ULL +
      (u64)value.width*127ULL + grouped.halves.first*257ULL +
      grouped.halves.second*8191ULL + (u64)grouped.bias*65537ULL;
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  struct format_value value={(unsigned char)p->argument[0],
      (unsigned char)p->argument[1], (short)p->argument[2], (int)p->argument[3]};
  struct grouped_value grouped={{(unsigned short)p->argument[1],
      (unsigned short)(p->argument[2] >> 16)}, (int)p->argument[4]};
  value=v_record_update(value,p->argument[4]);
  p->result=v_record_observe(value,grouped);
  p->argument[3]=((u64)(unsigned)value.width << 32) |
      ((u64)(unsigned short)value.precision << 16) | ((u64)value.base << 8) | value.flags;
  return 0;
}
#elif defined(IMMUTABLE_RECORD_SENTINEL_CONTROL)
struct sentinel_record { unsigned char id[16]; u64 value; unsigned code, flags; };
static const struct sentinel_record sentinel_records[257] = {
  [0 ... 254] = {"ENTRY", 13, 7, 0},
  [255] = {"LAST", 97, 11, 0},
  [256] = {{0}, 0, 0, 0}
};
extern const unsigned char sentinel_classes[];
static volatile u64 sentinel_effect;
__attribute__((noinline))
u64 v_sentinel_walk(u64 wanted, u64 salt) {
  const struct sentinel_record *p = sentinel_records;
  u64 row = 0, sum = salt;
  do {
    sentinel_effect = (sentinel_effect + p->value) ^ ((u64)p->code << 1);
    if (sentinel_classes[(unsigned char)(salt + row)] & 68) sum ^= p->value;
    else sum += p->code;
    if (row == wanted) return sum ^ (row << 48);
    ++row;
    ++p;
  } while (p->id[0]);
  return sum ^ (row << 48) ^ 0x8000000000000000ULL;
}
const unsigned char sentinel_classes[256] = {
  [0 ... 63] = 2, [64 ... 127] = 68, [128 ... 191] = 65, [192 ... 255] = 0
};
// Build the query through a compiled scalar export, then match immutable
// records with a real nested predicate and early exits.
__attribute__((noinline))
u64 v_record_key(u64 selector) {
  static const unsigned keys[4] = {0x52544e45, 0x5453414c, 0x21444142, 0x72746e65};
  return keys[selector & 3];
}
__attribute__((noinline))
u64 v_record_match(u64 wanted, u64 salt) {
  u64 key = v_record_key(wanted), row = 0;
  unsigned code = wanted & 4 ? 11 : 7;
  const struct sentinel_record *p = sentinel_records;
  do {
    if (p->code == code) {
      unsigned byte;
#pragma clang loop unroll(disable)
      for (byte = 0; byte < 4; ++byte) {
        unsigned char c = key >> (byte * 8);
        if ((sentinel_classes[c] & 68) && p->id[byte] != c) break;
      }
      if (byte == 4) return salt ^ (row << 48) ^ p->value;
    }
    ++p;
    ++row;
  } while (p->id[0]);
  return salt ^ (row << 48) ^ 0x8000000000000000ULL;
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  sentinel_effect = p->argument[2];
  p->argument[4] = v_sentinel_walk(p->argument[0], p->argument[1]);
  p->result = v_record_match(p->argument[0], p->argument[1]);
  p->argument[3] = sentinel_effect;
  return 0;
}
#elif defined(REWRITTEN_READ_CALL_CONTROL)
struct read_words { u64 first, second; };
__attribute__((noinline, used))
static int bcmp(const void *left, const void *right, u64 length) {
  const unsigned char *a = left, *b = right;
  for (u64 i = 0; i < length; ++i)
    if (a[i] != b[i]) return 1;
  return 0;
}
__attribute__((noinline))
u64 v_read_compare(const struct read_words *a, const struct read_words *b) {
  int result = bcmp(a, b, sizeof(*a));
  // Magnitude remains observable, so the equality-only lowering must preserve
  // this real call. Late backend expansion would read its rewritten argument.
  return (result == 0 ? a->first ^ a->second : a->second + b->first) ^
      ((u64)(unsigned)result << 32);
}
static volatile u64 discarded_observation;
static __attribute__((noinline))
int v_discarded_result(u64 a, u64 b, u64 c, u64 d, u64 e, u64 f, u64 g) {
  discarded_observation = a + b*3 + c*5 + d*7 + e*11 + f*13 + g*17;
  return (int)(a ^ b);
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  struct read_words a = {p->argument[1], p->argument[2]}, b = a;
  if (p->argument[0] & 1) b.second ^= p->argument[3] | 1;
  v_discarded_result(p->argument[0], p->argument[1], p->argument[2],
      p->argument[3], p->argument[4], a.first, b.second);
  p->result = v_read_compare(&a, &b);
  p->argument[3] = discarded_observation;
  p->argument[4] = b.second;
  return 0;
}
#elif defined(MULTIPLY_OVERFLOW_CONTROL)
__attribute__((noinline))
u64 v_mul_low(u64 a, u64 b) { return a * b; }
__attribute__((noinline))
u64 v_mul_flags(u64 a, u64 b) {
  long long s64;
  u64 u64_result;
  int s32;
  unsigned u32;
  short s16;
  unsigned short u16;
  signed char s8;
  unsigned char u8;
  return (u64)__builtin_mul_overflow((long long)a, (long long)b, &s64) |
      ((u64)__builtin_mul_overflow(a, b, &u64_result) << 1) |
      ((u64)__builtin_mul_overflow((int)a, (int)b, &s32) << 2) |
      ((u64)__builtin_mul_overflow((unsigned)a, (unsigned)b, &u32) << 3) |
      ((u64)__builtin_mul_overflow((short)a, (short)b, &s16) << 4) |
      ((u64)__builtin_mul_overflow((unsigned short)a, (unsigned short)b, &u16) << 5) |
      ((u64)__builtin_mul_overflow((signed char)a, (signed char)b, &s8) << 6) |
      ((u64)__builtin_mul_overflow((unsigned char)a, (unsigned char)b, &u8) << 7);
}
__attribute__((noinline))
u64 v_mul_narrow(u64 a, u64 b) {
  int x;
  short y;
  signed char z;
  __builtin_mul_overflow((int)a, (int)b, &x);
  __builtin_mul_overflow((short)a, (short)b, &y);
  __builtin_mul_overflow((signed char)a, (signed char)b, &z);
  return (unsigned)x ^ ((u64)(unsigned short)y << 32) ^ ((u64)(unsigned char)z << 48);
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  u64 a = p->argument[1], b = p->argument[2];
  u64 c = p->argument[3], d = p->argument[4];
  // Include the signed-minimum corner alongside the common strided corpus.
  // The oracle compiles this unchanged driver.
  if (!(p->argument[0] & 63)) {
    a = 1ULL << 63;
    b = ~0ULL;
  }
  p->argument[1] = a;
  p->argument[2] = b;
  p->result = v_mul_low(a, b);
  p->argument[0] = v_mul_narrow(a, b);
  p->argument[3] = v_mul_flags(a, b);
  p->argument[4] = v_mul_low(c, d) ^ (v_mul_flags(c, d) << 17) ^ v_mul_narrow(c, d);
  return 0;
}
#elif defined(CONSTANT_FIELD_READ_CONTROL)
struct v_cap_descriptor { const char *name; unsigned leaf; unsigned char reg; unsigned mask; };
#define CAP(i) { "cap", (i) / 9, (i) % 3, 1U << (((i) * 7) % 32) }
static const struct v_cap_descriptor v_cap_descriptors[] = {
  CAP(0), CAP(1), CAP(2), CAP(3), CAP(4), CAP(5), CAP(6), CAP(7), CAP(8),
  CAP(9), CAP(10), CAP(11), CAP(12), CAP(13), CAP(14), CAP(15), CAP(16), CAP(17)
};
#undef CAP
unsigned v_cap_words[8];
__attribute__((noinline))
u64 v_constant_field_read(unsigned index) {
  const struct v_cap_descriptor *d = &v_cap_descriptors[index];
  return (v_cap_words[d->leaf * 4 + d->reg] & d->mask) >> __builtin_ctz(d->mask);
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
#define WORD(i) v_cap_words[i] = p->argument[1 + ((i) % 4)] ^ ((i) * 1009U)
  WORD(0); WORD(1); WORD(2); WORD(3); WORD(4); WORD(5); WORD(6); WORD(7);
#undef WORD
  unsigned index = p->argument[0] % 18;
  p->result = v_constant_field_read(index);
  p->argument[1] = v_constant_field_read((index + 7) % 18);
  p->argument[2] = v_constant_field_read((index + 13) % 18);
  p->argument[3] = v_cap_words[index % 8];
  return 0;
}
#elif defined(FINITE_RECORD_READ_CONTROL)
// Keep visible shared storage: each case changes fields before reading them.
struct v_padded_record { unsigned char a; unsigned short b; unsigned c; u64 d; };
struct v_three_record { u64 a, b, c; };
struct v_padded_record v_shared_padded[4];
struct v_three_record v_shared_three[4];
__attribute__((noinline))
u64 v_finite_padded_read(unsigned index) {
  return (u64)v_shared_padded[index].a +
      (u64)v_shared_padded[index].b * 17 +
      (u64)v_shared_padded[index].c * 31 + v_shared_padded[index].d * 67;
}
__attribute__((noinline))
u64 v_finite_three_read(unsigned index) {
  return v_shared_three[index].a ^
      (v_shared_three[index].b * 17 + v_shared_three[index].c * 31);
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
#define ROW(i) \
  v_shared_padded[i].a = p->argument[1] + (i) * 71; \
  v_shared_padded[i].b = p->argument[2] + (i) * 101; \
  v_shared_padded[i].c = p->argument[3] + (i) * 1009; \
  v_shared_padded[i].d = p->argument[4] + (i) * 123; \
  v_shared_three[i].a = p->argument[1] + (i) * 17; \
  v_shared_three[i].b = p->argument[2] + (i) * 31; \
  v_shared_three[i].c = p->argument[3] + (i) * 101
  ROW(0); ROW(1); ROW(2); ROW(3);
#undef ROW
  unsigned index = p->argument[0] & 3;
  p->result = v_finite_padded_read(index);
  p->argument[1] = v_finite_three_read(index);
  p->argument[2] = v_finite_padded_read(index ^ 1);
  p->argument[3] = v_finite_three_read(index ^ 2);
  return 0;
}
#elif defined(BOUND_REGISTER_RESULT_CONTROL)
// Bound public aggregate helpers keep their exports. Their real direct calls
// can use the original source body in the caller's frame on BPF.
struct register_pair { u64 first, second; };
static volatile u64 register_effect;
__attribute__((noinline))
struct register_pair v_bound_pair(u64 x, u64 y) {
  register_effect = x ^ y;
  struct register_pair pair = {x * 17 + y, x & 1 ? x ^ y : x - y};
  return pair;
}
__attribute__((noinline))
struct register_pair v_bound_nested(u64 x, u64 y, u64 z) {
  struct register_pair pair = v_bound_pair(x, y);
  pair.first += z;
  pair.second ^= z;
  return pair;
}
__attribute__((noinline))
u64 v_bound_observe(u64 x, u64 y, u64 z) {
  struct register_pair pair = v_bound_nested(x, y, z);
  return pair.first * 31 + pair.second * 67 + register_effect * 127;
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  p->result = v_bound_observe(p->argument[0], p->argument[1], p->argument[2]);
  p->argument[3] = v_bound_observe(p->argument[2], p->argument[3], p->argument[4]);
  p->argument[4] = register_effect;
  return 0;
}
#elif defined(REGISTER_RESULT_CONTROL)
// Native two-register return ABI, private helper with a normal scalar call.
struct register_pair { u64 first, second; };
__attribute__((noinline))
u64 v_register_leaf(u64 x) { return x * 0x9e3779b97f4a7c15ULL + 17; }
static __attribute__((noinline))
struct register_pair v_register_pair(u64 x, u64 y) {
  struct register_pair pair;
  pair.first = v_register_leaf(x) + y;
  pair.second = x & 1 ? (x ^ y) : (x - y);
  return pair;
}
__attribute__((noinline))
u64 v_register_observe(u64 x, u64 y) {
  struct register_pair pair = v_register_pair(x, y);
  return pair.first * 31 + pair.second * 67;
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  p->result = v_register_observe(p->argument[0], p->argument[1]);
  p->argument[3] = v_register_observe(p->argument[2], p->argument[4]);
  p->argument[4] = v_register_leaf(p->argument[4]);
  return 0;
}
#elif defined(BYVAL_CONTROL)
// Compile this variant with the native LLVM ABI, then lower it to BPF.
// Padding is initialized and observed; volatile members expose lost copies.
struct byval_record { volatile u64 head; u64 middle; volatile u64 tail; unsigned char end; };
__attribute__((noinline))
u64 byval_copy(u64 a, int b, u64 c, unsigned d, volatile u64 *out,
    struct byval_record value) {
  *out = a + (u64)b * 17;
  value.head += c;
  value.tail ^= d;
  return value.head + value.middle * 31 + value.tail * 67 +
      value.end * 127 + ((unsigned char *)&value)[sizeof(value) - 1] * 257;
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  struct byval_record value;
  __builtin_memset(&value, p->argument[4] & 255, sizeof(value));
  value.head = p->argument[0]; value.middle = p->argument[1];
  value.tail = p->argument[2]; value.end = p->argument[3];
  p->result = byval_copy(p->argument[0], (int)p->argument[1], p->argument[2],
      (unsigned)p->argument[3], &value.head, value);
  p->argument[3] = value.head;
  p->argument[4] = value.tail;
  return 0;
}
#else
__attribute__((noinline))
u64 seven(u64 a, int b, u64 c, unsigned d, signed char e, unsigned short f, u64 g) {
  return a * 0x9e3779b97f4a7c15ULL + (u64)b * 17 + c * 31 +
         (u64)d * 67 + (u64)e * 127 + (u64)f * 257 + g * 65537;
}
// A source pointer result does not change the input-register budget. Exercise
// NULL and encoded error pointers without comparing native/BPF addresses.
__attribute__((noinline))
void *seven_pointer_result(u64 a, int b, u64 c, unsigned d, signed char e,
    unsigned short f, u64 g) {
  u64 bits = a * 0x9e3779b97f4a7c15ULL + (u64)b * 17 + c * 31 +
      (u64)d * 67 + (u64)e * 127 + (u64)f * 257 + g * 65537;
  return bits & 1 ? (void *)0 : (void *)(0ULL - ((bits >> 1) % 4095 + 1));
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  if (p->argument[0] & 128) {
    p->result = (u64)seven_pointer_result(p->argument[0], (int)p->argument[1],
        p->argument[0] ^ p->argument[1], (unsigned)(p->argument[1] >> 32),
        (signed char)p->argument[2], (unsigned short)p->argument[3], p->argument[4]);
    return 0;
  }
  p->result = seven(p->argument[0], (int)p->argument[1],
      p->argument[0] ^ p->argument[1], (unsigned)(p->argument[1] >> 32),
      (signed char)p->argument[2], (unsigned short)p->argument[3], p->argument[4]);
  return 0;
}
#endif
char __v_license[] __attribute__((section("license"), used)) = "GPL";
