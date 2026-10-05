// SPDX-License-Identifier: GPL-2.0-only
/* A test fixture: keep current's typed pointer alongside its numeric tag uses. */
#define SEC(name) __attribute__((section(name), used))
struct task_struct;
extern struct task_struct *current_task;
struct state {
	unsigned long mask, tagged, native_address, scalar_address;
	unsigned int pid, pad;
} state;

SEC("syscall") int task_address(void *ctx)
{
	unsigned long current_word;
	asm("movq %%gs:%a1, %0" : "=r" (current_word) : "i" (&current_task));
	state.tagged = current_word | state.mask;
	state.native_address = current_word;
	state.scalar_address = ((unsigned long (*)(void))35)();
	state.pid = *(volatile unsigned int *)((char *)current_word + PID_OFFSET);
	return 0;
}
char _license[] SEC("license") = "GPL";
