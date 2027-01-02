// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
struct input {uint64_t words[1024], n, start, clump, result[2], prefix, left, right;};
struct input periodic_bitmap_input;
extern uint64_t _find_next_bit(const uint64_t *,uint64_t,uint64_t);
extern uint64_t find_next_clump8(uint64_t *,const uint64_t *,uint64_t,uint64_t);
__attribute__((noinline)) void compare_complete(struct input *p) {
 ++p->prefix;
 p->result[0]=_find_next_bit(p->words,p->n,p->start);
 p->result[1]=find_next_clump8(&p->clump,p->words,p->n,p->start);
}
int __attribute__((section("syscall"))) periodic_bitmap_entry(void *unused) {
 compare_complete(&periodic_bitmap_input);return 0;
}
char periodic_bitmap_license[] __attribute__((section("license")))="GPL";
