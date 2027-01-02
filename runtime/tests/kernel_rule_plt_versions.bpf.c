// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifndef L6_PLT_SYMBOL
#define L6_PLT_SYMBOL l6_plt_target
#endif
#ifndef L6_PLT_BIAS
#define L6_PLT_BIAS 94
#endif
#ifdef L6_PLT_HOLD
struct gate { unsigned entered, left, expired; };
volatile struct gate gates[4];
struct task_struct { char comm[16]; } __attribute__((preserve_access_index));
static struct task_struct *(*current_task)(void)=(void *)158;
static void hold(long value)
{
 if(value<0 || value>=4)return;
 unsigned slot=value;
 struct task_struct *task=current_task();
 gates[slot].entered=1;
 /* Stock MAY_GOTO bounds this volatile poll to its 250ms time slice.
  * Encoding is upstream selftests/bpf/bpf_experimental.h cond_break. */
 while(*(volatile char *)&task->comm[0]=='H') {
  asm volatile goto("1:.byte 0xe5; .byte 0; .long ((%l[expired]-1b-8)/8)&0xffff; .short 0" :::: expired);
 }
 goto done;
expired:
 gates[slot].expired=1;
done:
 gates[slot].left=1;
}
#else
static void hold(long value) {}
#endif
__attribute__((noinline)) long L6_PLT_SYMBOL(long value) { hold(value); return value + L6_PLT_BIAS; }
__attribute__((section("socket")))
int load(unsigned long *context) { return L6_PLT_SYMBOL(context[0]); }
char _license[] __attribute__((section("license"))) = "GPL";
