// SPDX-License-Identifier: GPL-2.0-only
#include <stdint.h>
struct input {
 unsigned char a[512],b[512];
 uint64_t length,a_offset,b_offset,nulls,prefix;
 int32_t result;uint32_t padding;
 uint64_t left,right;
};
struct input multiple_loop_input;
extern int memcmp(const void *,const void *,unsigned long);
__attribute__((noinline)) void compare_complete(struct input *p) {
 ++p->prefix;
 p->result=memcmp(p->nulls&1?0:p->a+(p->a_offset&7),
                  p->nulls&2?0:p->b+(p->b_offset&7),p->length);
}
int __attribute__((section("syscall"))) multiple_loop_entry(void *context) {
 compare_complete(&multiple_loop_input);return 0;
}
char multiple_loop_license[] __attribute__((section("license")))="GPL";
