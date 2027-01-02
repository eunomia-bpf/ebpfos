// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Multiword integer results, including a call that also needs scalar packets.
typedef unsigned long long u64;
typedef unsigned short u16;
struct pair { u64 low, high; };
// Ten source bytes; the native register result {i64,i16} allocates sixteen.
struct compact {
  union { u16 words[4]; u16 mask; };
  signed char frame;
  unsigned char mode:3, meta:5;
};
struct input { u64 argument[5], result; };
#ifdef INTEGER_RESULT_CALLER_BINDINGS
struct large_result { u64 low, high, effect; };
static __attribute__((noinline)) struct large_result integer_large(u64 a,u64 b) {
  return (struct large_result){a+b, (a*257)^b, (a<<17)|(b>>47)};
}
#ifdef INTEGER_RESULT_DISTANCE_READS
static __attribute__((noinline)) struct large_result integer_reader(const u64 *src,u64 count) {
  const u64 *cursor=src;
  u64 value=0, steps=0;
  count=(count&3)+1;
  while(count--) {
    value^=*cursor;
    ++steps;
    if(!count)break;
    cursor+=(*cursor&3)+1;
  }
  return (struct large_result){value, (u64)((const char *)cursor-(const char *)src), steps};
}
#endif
__attribute__((noinline)) u64 integer_large_observe(u64 a,u64 b) {
  const struct large_result result=integer_large(a,b);
  u64 observed=result.low^(result.high*65537)^(result.effect*8191);
#ifdef INTEGER_RESULT_DISTANCE_READS
  u64 data[16];
  for(unsigned i=0;i<16;++i)data[i]=(a+i*257)^(b+i*65537);
  const struct large_result read=integer_reader(data+(a&3),b);
  observed^=read.low^(read.high*65537)^(read.effect*8191);
#endif
  return observed;
}
#endif
static u64 configured;
__attribute__((noinline)) void integer_configure(u64 seed) { configured = seed; }
__attribute__((noinline)) struct pair integer_seed(u64 value) {
  return (struct pair){value ^ configured, (value << 13) | (value >> 51)};
}
__attribute__((noinline)) struct pair integer_combine(struct pair a, struct pair b,
                                                     u64 factor, unsigned char bias) {
  configured += bias;
  return (struct pair){a.low + b.high * factor + configured,
                      a.high ^ b.low ^ configured};
}
__attribute__((noinline)) u64 integer_observe(void) { return configured; }
__attribute__((noinline)) struct compact integer_compact(u64 bits, unsigned char frame,
                                                        unsigned char flags) {
  struct compact p = {};
  for (unsigned i = 0; i < 4; ++i) p.words[i] = (u16)(bits >> (16*i));
  p.frame = (signed char)frame; p.mode = flags; p.meta = flags >> 3;
  return p;
}
__attribute__((noinline)) struct compact integer_mix_compact(struct compact a,
    struct compact b, unsigned char choice) {
  struct compact p = {};
  // Select numeric lanes without introducing a separate stack-address test.
  u64 aw = (u64)a.words[0] | ((u64)a.words[1] << 16) |
           ((u64)a.words[2] << 32) | ((u64)a.words[3] << 48);
  u64 bw = (u64)b.words[0] | ((u64)b.words[1] << 16) |
           ((u64)b.words[2] << 32) | ((u64)b.words[3] << 48);
  p.words[0] = (u16)(aw >> (16 * (choice & 3))) ^ b.mask;
  p.words[1] = (u16)(bw >> (16 * ((choice >> 2) & 3))) + a.mask;
  p.words[2] = a.words[2] ^ b.words[1];
  p.words[3] = a.words[3] + b.words[3];
  p.frame = (signed char)(a.frame + b.frame + choice);
  p.mode = a.mode ^ b.mode; p.meta = a.meta + b.meta + choice;
  return p;
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  integer_configure(p->argument[2] ^ p->argument[4]);
  struct pair a = integer_seed(p->argument[0]);
  struct pair b = integer_seed(p->argument[1]);
  struct pair result = integer_combine(a, b, p->argument[3], (unsigned char)p->argument[4]);
  struct compact c = integer_compact(p->argument[0], (unsigned char)p->argument[1],
                                     (unsigned char)p->argument[4]);
  struct compact d = integer_compact(p->argument[2], (unsigned char)p->argument[3],
                                     (unsigned char)(p->argument[4] >> 8));
  c = integer_mix_compact(c, d, (unsigned char)p->argument[4]);
  p->argument[0] = (u64)c.words[0] | ((u64)c.words[1] << 16) |
                   ((u64)c.words[2] << 32) | ((u64)c.words[3] << 48);
  p->argument[1] = (unsigned char)c.frame | ((u64)c.mode << 8) | ((u64)c.meta << 11);
  p->argument[3] = result.high;
  p->argument[4] = integer_observe();
  p->result = result.low;
#ifdef INTEGER_RESULT_CALLER_BINDINGS
  p->result ^= integer_large_observe(p->argument[0],p->argument[1]);
#endif
  return 0;
}
