// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
#include <stdbool.h>
struct atomic64_t { int64_t counter; };
extern struct atomic64_t vm_node_stat[61];
extern bool inactive_is_low(unsigned);
struct input {int64_t inactive,active;uint32_t index,result;uint64_t prefix,left,right;};
struct input short_loop_input;
__attribute__((noinline)) void compare_complete(struct input *p) {
 unsigned index=p->index%60;
 vm_node_stat[index].counter=p->inactive;
 vm_node_stat[index+1].counter=p->active;
 ++p->prefix;p->result=inactive_is_low(index);
}
int __attribute__((section("syscall"))) short_loop_entry(void *context) {
 compare_complete(&short_loop_input);return 0;
}
char short_loop_license[] __attribute__((section("license")))="GPL";
