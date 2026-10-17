#define TWO(M) M(0) M(1)
#define EIGHT(M) TWO(M) M(2) M(3) M(4) M(5) M(6) M(7)
#define SIXTYFOUR(M) EIGHT(M) M(8) M(9) M(10) M(11) M(12) M(13) M(14) M(15) \
 M(16) M(17) M(18) M(19) M(20) M(21) M(22) M(23) M(24) M(25) M(26) M(27) \
 M(28) M(29) M(30) M(31) M(32) M(33) M(34) M(35) M(36) M(37) M(38) M(39) \
 M(40) M(41) M(42) M(43) M(44) M(45) M(46) M(47) M(48) M(49) M(50) M(51) \
 M(52) M(53) M(54) M(55) M(56) M(57) M(58) M(59) M(60) M(61) M(62) M(63)
#if TARGETS == 2
#define TARGET_LIST TWO
#elif TARGETS == 8
#define TARGET_LIST EIGHT
#elif TARGETS == 64
#define TARGET_LIST SIXTYFOUR
#else
#error TARGETS must be 2, 8 or 64
#endif
#define BODY(N) __attribute__((noinline)) int target_##N(unsigned char x) { \
  return (unsigned)x ^ (N + 1); }
TARGET_LIST(BODY)
__attribute__((noinline)) int dispatch_work(unsigned char x) {
#if MODE == 0
  return target_0(x);
#elif MODE == 1
  switch (x & (TARGETS - 1)) {
#define CASE(N) case N: return target_##N(x);
    TARGET_LIST(CASE)
  }
  __builtin_unreachable();
#elif MODE == 2
#define ADDRESS(N) target_##N,
  static int (*const targets[])(unsigned char) = {TARGET_LIST(ADDRESS)};
  return targets[x & (TARGETS - 1)](x);
#else
#error MODE must be 0 (direct), 1 (closed switch), or 2 (native indirect)
#endif
}
