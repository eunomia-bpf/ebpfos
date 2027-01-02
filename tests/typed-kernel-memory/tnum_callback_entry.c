// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long u64;
struct tnum_callback_input {
 u64 size,value,mask;unsigned char bytes[80];int result;unsigned pad;
 u64 prefix,left,right;
};
struct tnum_callback_input tnum_callback_input;
// This is the extracted function's physical value ABI; value/mask are the
// two fields of the original source struct tnum.
extern int tnum_sbin(char *,u64,u64,u64);
__attribute__((noinline)) void tnum_compare_complete(void) {
 struct tnum_callback_input *p=&tnum_callback_input;
 ++p->prefix;
 p->result=tnum_sbin((char *)p->bytes,p->size,p->value,p->mask);
}
#if defined(NULL_CALL)
int __attribute__((section("syscall"))) tnum_callback_entry(void *unused) {
 return tnum_sbin((char *)0,128,1,0);
}
#elif defined(SHORT_CALL)
unsigned char tnum_short_byte;
int __attribute__((section("syscall"))) tnum_callback_entry(void *unused) {
 return tnum_sbin((char *)&tnum_short_byte,128,1,0);
}
#else
int __attribute__((section("syscall"))) tnum_callback_entry(void *unused) {
 tnum_compare_complete();return 0;
}
#endif
char tnum_callback_license[] __attribute__((section("license")))="GPL";
