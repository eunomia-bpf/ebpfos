// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
extern uint64_t callback_debug_counted(uint64_t,uint64_t);
extern volatile uint64_t callback_debug_effects;
struct input {uint64_t token,seed,result,effects,prefix,left,right;};
struct input callback_debug_input;
__attribute__((noinline)) void compare_complete(struct input *p) {
 ++p->prefix;callback_debug_effects=17;
 p->result=callback_debug_counted(p->token,p->seed);
 p->effects=callback_debug_effects;
}
int __attribute__((section("syscall"))) callback_debug_entry(void *context) {
 compare_complete(&callback_debug_input);return 0;
}
char callback_debug_license[] __attribute__((section("license")))="GPL";
