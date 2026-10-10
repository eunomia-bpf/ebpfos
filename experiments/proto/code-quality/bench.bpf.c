extern int hex_to_bin(unsigned char);
long result;
__attribute__((section("raw_tp/sys_enter"))) int bench(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0; /* x86-64 getpid */
  long sum = 0;
  for (unsigned i = 0; i < 4096; ++i) sum += hex_to_bin((unsigned char)i);
  result = sum;
  return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";
