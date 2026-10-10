volatile unsigned char inputs[256];
long result;

__attribute__((noinline)) int leaf(unsigned char x) { return x ^ 1; }
__attribute__((noinline)) int dispatch(unsigned char x) { return leaf(x); }

#define ENTRY(NAME, WORK) \
__attribute__((section("raw_tp/sys_enter"))) int NAME(void *ctx) { \
  if (((unsigned long *)ctx)[1] != 39) return 0; \
  long sum = 0; \
  for (unsigned i = 0; i < 4096; ++i) { \
    unsigned char x = inputs[i & 255]; \
    sum += (WORK); \
  } \
  result = sum; \
  return 0; \
}
ENTRY(inline_work, x ^ 1)
ENTRY(one_call, leaf(x))
ENTRY(two_calls, dispatch(x))
char _license[] __attribute__((section("license"))) = "GPL";
