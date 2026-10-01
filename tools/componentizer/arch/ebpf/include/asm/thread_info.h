/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_THREAD_INFO_H
#define _ASM_EBPF_THREAD_INFO_H
#define THREAD_SIZE 8192
struct thread_info {
  unsigned long flags;
  unsigned int cpu;
  int preempt_count;
};
#define HAVE_TIF_NEED_RESCHED_LAZY
#include <asm-generic/thread_info_tif.h>
extern struct thread_info *ebpfos_thread_info(void)
  __attribute__((section(".ksyms")));
#define current_thread_info() ebpfos_thread_info()
#endif
