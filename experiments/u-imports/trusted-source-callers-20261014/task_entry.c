// SPDX-License-Identifier: GPL-2.0-only
// Test caller only. The original ptrace_may_access body is linked unchanged.
struct task_struct;
extern _Bool ptrace_may_access(struct task_struct *, unsigned int);
__attribute__((section("syscall"),used)) int task_scope(void *ctx)
{
 (void)ctx;
#ifdef INVALID_TASK
 struct task_struct *task=(struct task_struct *)(unsigned long)INVALID_TASK;
#else
 struct task_struct *task=((struct task_struct *(*)(void))(unsigned long)158)();
#endif
 return ptrace_may_access(task,9); // PTRACE_MODE_READ_FSCREDS, proc fd access
}
char task_license[] __attribute__((section("license"),used))="GPL";
