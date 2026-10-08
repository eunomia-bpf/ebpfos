// SPDX-License-Identifier: GPL-2.0-only
// Generic ABI control: pointers occur after the original register arguments.
typedef unsigned long word;
__attribute__((noinline)) word nine(word x, int y, word a, unsigned b,
    const word *p, signed char c, unsigned short d, const word *q, word seed) {
  if (!p || !q) return seed ^ x;
  return seed + x * 3 + (word)y * 5 + a * 7 + (word)b * 11 +
      *p * 13 + (word)c * 17 + (word)d * 19 + *q * 23;
}
struct context { word args[5]; word result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct context *ctx) {
  word p = ctx->args[2] ^ ctx->args[4], q = ctx->args[3] + ctx->args[1];
  ctx->result = nine(ctx->args[0], (int)ctx->args[1], ctx->args[2],
      (unsigned)ctx->args[3], (ctx->args[0] & 7) == 0 ? (const word *)0 : &p,
      (signed char)ctx->args[3], (unsigned short)ctx->args[4],
      (ctx->args[0] & 7) == 1 ? (const word *)0 : &q, ctx->args[4]);
  return 0;
}
char __v_license[] __attribute__((section("license"))) = "GPL";
