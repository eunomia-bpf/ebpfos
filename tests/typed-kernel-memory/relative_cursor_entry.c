// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long u64;
extern u64 length_group(u64,void *,void *) __asm__("strnlen.group");
extern u64 compare_group(void *,void *) __asm__("strcmp.group");
struct relative_input {
  u64 n,which,left;
  unsigned char a[257],b[257];
  u64 right,packet[2],record[128];
};
struct relative_input relative_input;
__attribute__((section("syscall"))) int relative_cursor_entry(void *context) {
  relative_input.packet[0]=(u64)relative_input.a;
  relative_input.packet[1]=(u64)((relative_input.which>>1)==7?relative_input.a:relative_input.b);
  return (relative_input.which&1)?compare_group(relative_input.packet,relative_input.record):
      length_group(relative_input.n,relative_input.packet,relative_input.record);
}
char relative_license[] __attribute__((section("license")))="GPL";
