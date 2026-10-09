// SPDX-License-Identifier: GPL-2.0-only
// Generic ABI control: pointers occur after the original register arguments.
typedef unsigned long word;
// Ignored callback context slots must not occupy pointer registers or place
// pointer values in the scalar tail. The two observed pointers stay pointers.
__attribute__((noinline)) word six_with_unused(const word *p, const word *q,
    void *a, void *b, void *c, word seed) {
  (void)a; (void)b; (void)c;
  if (!p || !q) return seed;
  return *p * 13 + *q * 23 + seed * 29;
}
// Read-only inputs can use address words; each original load is checked in
// a real global reader, including its source volatile width and alignment.
__attribute__((noinline)) word six_with_reads(const volatile word *p,
    const volatile word *q, const volatile word *r, const volatile word *s,
    const volatile word *t, word seed) {
  if (!p) return seed;
  return *p*13 + *q*23 + *r*31 + *s*47 + *t*67 + seed*29;
}
__attribute__((noinline)) word address_words(word a, word b, word c, word d) {
  return (a & 7) + (b >> 32) * 17 + (c ^ d) * 257;
}
// Four source pointers carry only address values to an integer observer;
// the remaining pointer keeps its ordinary checked memory contract.
__attribute__((noinline)) word five_addresses(const word *p, void *a, void *b,
    void *c, void *d, word seed) {
  word bits = address_words((word)a, (word)b, (word)c, (word)d);
  return bits + seed + (p ? *p : 0);
}
__attribute__((noinline)) word nine(word x, int y, word a, unsigned b,
    const word *p, signed char c, unsigned short d, const word *q, word seed) {
  if (!p || !q) return seed ^ x;
  return seed + x * 3 + (word)y * 5 + a * 7 + (word)b * 11 +
      *p * 13 + (word)c * 17 + (word)d * 19 + *q * 23;
}
struct context { word args[5]; word result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct context *ctx) {
  word p = ctx->args[2] ^ ctx->args[4], q = ctx->args[3] + ctx->args[1];
  if (ctx->args[0] & 512) {
    volatile word *words = ctx->args;
    if (words[0] & 8)
      ctx->result = six_with_reads(&p, &q, &ctx->args[2], &ctx->args[3],
          &ctx->args[4], words[0]);
    else
      ctx->result = six_with_reads((const volatile word *)0, &q, &ctx->args[2],
          &ctx->args[3], &ctx->args[4], words[0]);
    return 0;
  }
  if (ctx->args[0] & 256) {
    ctx->result = six_with_unused((ctx->args[0] & 7) == 0 ? (const word *)0 : &p,
        (ctx->args[0] & 7) == 1 ? (const word *)0 : &q, (void *)&p,
        (void *)&q, (void *)ctx, ctx->args[0]);
    return 0;
  }
  if (ctx->args[0] & 128) {
    ctx->result = five_addresses((ctx->args[0] & 7) == 0 ? (const word *)0 : &p,
        (void *)ctx->args[1], (void *)ctx->args[2], (void *)ctx->args[3],
        (void *)ctx->args[4], ctx->args[0]);
    return 0;
  }
  ctx->result = nine(ctx->args[0], (int)ctx->args[1], ctx->args[2],
      (unsigned)ctx->args[3], (ctx->args[0] & 7) == 0 ? (const word *)0 : &p,
      (signed char)ctx->args[3], (unsigned short)ctx->args[4],
      (ctx->args[0] & 7) == 1 ? (const word *)0 : &q, ctx->args[4]);
  return 0;
}
char __v_license[] __attribute__((section("license"))) = "GPL";
