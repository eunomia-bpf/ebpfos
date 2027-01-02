// SPDX-License-Identifier: GPL-2.0-only OR MIT
// One source-scope/reference family. It uses the actual configured Linux
// primitive definitions; the compiler must retain their stock scope calls.
#include <linux/sched.h>
#include <linux/sched/task.h>
#include <linux/rcupdate.h>
#include <linux/pid.h>
#include <linux/time.h>
extern struct task_struct *bpf_task_acquire(struct task_struct *)
 __attribute__((section(".ksyms")));
#ifdef EBPFOS_TEST_PREEMPT_SCOPES
// The existing sleepability control uses the kernel header's exact prototype.
extern typeof(put_timespec64) put_timespec64 __attribute__((section(".ksyms")));
#endif
static __always_inline int source_family(int *input,int mode)
{
 struct task_struct *task;int result=0;
#ifdef EBPFOS_TEST_PREEMPT_SCOPES
 preempt_disable();
 if(mode==4)preempt_disable();
#endif
 if(mode)rcu_read_lock();
 if(mode==4)rcu_read_lock();
 task=find_task_by_vpid(*input);
 if(mode==2 || mode==4 || mode==5)rcu_read_unlock();
 if(mode==5)rcu_read_lock();
 if(!task) {
  if(mode==3 || mode>=7)rcu_read_unlock();
  goto done;
 }
 if(mode==3 || mode>=7) {
  task=bpf_task_acquire(task);
  if(!task) {rcu_read_unlock();goto done;}
  rcu_read_unlock();
 }
 result=task->pid;
 if(mode==2 || mode==5) {
  task=bpf_task_acquire(task);
  if(task)put_task_struct_rcu_user(task);
 } else if(mode==3 || mode==6 || mode==7) {
  put_task_struct_rcu_user(task);
  if(mode==7)put_task_struct_rcu_user(task);
 } else if(mode==8) {
  put_task_struct_rcu_user((struct task_struct *)((char *)task+8));
 }
 done:
 if(mode==1 || mode==4 || mode==5 || mode==6)rcu_read_unlock();
#ifdef EBPFOS_TEST_PREEMPT_SCOPES
 if(mode==4)preempt_enable();
 preempt_enable();
#endif
 return result;
}
#define CASE(number) \
 __attribute__((section("syscall"),used)) int scope_case_##number(int *input) \
 {return source_family(input,number);}
CASE(0) CASE(1) CASE(2) CASE(3) CASE(4)
CASE(5) CASE(6) CASE(7) CASE(8) CASE(9)
#ifdef EBPFOS_TEST_PREEMPT_SCOPES
__attribute__((section("syscall"),used)) int scope_case_10(int *input)
{preempt_disable();return *input;}
__attribute__((section("syscall"),used)) int scope_case_11(int *input)
{preempt_enable();return *input;}
__attribute__((section("syscall"),used)) int scope_case_12(int *input)
{preempt_disable();preempt_disable();preempt_enable();return *input;}
__attribute__((section("syscall"),used)) int scope_case_13(int *input)
{struct timespec64 time={};preempt_disable();put_timespec64(&time,0);preempt_enable();return *input;}

// Keep these as real BPF subprogram calls. Context and borrowed/owned values
// cross call/return boundaries; no test wrapper supplies an extra reference.
static __attribute__((__noinline__)) void enter_scope(void)
{preempt_disable();rcu_read_lock();}
static __attribute__((__noinline__)) struct task_struct *enter_lookup(int *input)
{enter_scope();return find_task_by_vpid(*input);}
static __attribute__((__noinline__)) void leave_scope(void)
{rcu_read_unlock();preempt_enable();}
static __always_inline int cross_call_family(int *input,int mode)
{
 struct task_struct *task,*owned=0;int result=0;
 if(mode==19)enter_scope();
 task=enter_lookup(input);
 if(mode==16 && task)owned=bpf_task_acquire(task);
 if(mode==15 || mode==16 || mode==18 || mode==20 || mode==21)leave_scope();
 if(mode==18 || mode==21)enter_scope();
 if(mode==16) {
  if(owned){result=owned->pid;put_task_struct_rcu_user(owned);}
 } else if(task)result=task->pid;
 if((mode==15 || mode==18) && task) {
  owned=bpf_task_acquire(task);
  if(owned)put_task_struct_rcu_user(owned);
 }
 if(mode==14 || mode==18 || mode==19 || mode==21)leave_scope();
 if(mode==19)leave_scope();
 return result;
}
#define CROSS_CASE(number) \
 __attribute__((section("syscall"),used)) int scope_case_##number(int *input) \
 {return cross_call_family(input,number);}
CROSS_CASE(14) CROSS_CASE(15) CROSS_CASE(16)
CROSS_CASE(17) CROSS_CASE(18) CROSS_CASE(19)
CROSS_CASE(20) CROSS_CASE(21)
#endif
char native_scope_family_license[] __attribute__((section("license"),used))="GPL";
