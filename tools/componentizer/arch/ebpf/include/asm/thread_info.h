/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_THREAD_INFO_H
#define _ASM_EBPF_THREAD_INFO_H
#define THREAD_SIZE 8192
struct thread_info {
  unsigned long flags;
  unsigned int cpu;
  int preempt_count;
};
#define TIF_NEED_RESCHED 0
#define TIF_SIGPENDING 1
#define TIF_NOTIFY_SIGNAL 2
#define TIF_NOTIFY_RESUME 3
#define _TIF_NEED_RESCHED (1UL << TIF_NEED_RESCHED)
#define _TIF_SIGPENDING (1UL << TIF_SIGPENDING)
#define _TIF_NOTIFY_SIGNAL (1UL << TIF_NOTIFY_SIGNAL)
#define _TIF_NOTIFY_RESUME (1UL << TIF_NOTIFY_RESUME)
extern struct thread_info *ebpfos_thread_info(void)
  __attribute__((section(".ksyms")));
#define current_thread_info() ebpfos_thread_info()
#endif
