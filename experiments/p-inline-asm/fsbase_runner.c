/* SPDX-License-Identifier: GPL-2.0-only */
/* Set the same task FS input only around the actual BPF test-run syscall. */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <asm/prctl.h>
#include <errno.h>
#include "fsbase_context.h"

static int fsbase_test_run(int fd,struct bpf_test_run_opts *opts)
{
 unsigned long saved;
 if (syscall(SYS_arch_prctl,ARCH_GET_FS,&saved)) return -errno;
 const unsigned *request=opts->ctx_in;
 union bpf_attr attr={.test.prog_fd=fd,.test.ctx_size_in=opts->ctx_size_in,
  .test.ctx_in=(unsigned long)opts->ctx_in,.test.repeat=opts->repeat};
 long number=SYS_arch_prctl,operation=ARCH_SET_FS;
 unsigned long base=fsbase_input(request[1]&511);
 long status,restored;
 /* All three syscalls share one asm block: libc and compiler TLS accesses
  * occur only with the original FS restored. A failed setter changes no FS. */
 asm volatile("xorq %1,%1; syscall; movq %%rax,%0; testq %%rax,%%rax; jnz 1f;"
  "movq $%c7,%%rax; movq $%c8,%%rdi; movq %5,%%rsi; movq $%c9,%%rdx; syscall;"
  "movq %%rax,%0; movq $%c10,%%rax; movq $%c11,%%rdi; movq %6,%%rsi; syscall;"
  "movq %%rax,%1; 1:"
  : "=&r"(status),"=&r"(restored),"+a"(number),"+D"(operation),"+S"(base)
  : "r"(&attr),"r"(saved),"i"(SYS_bpf),"i"(BPF_PROG_TEST_RUN),
    "i"(sizeof(attr)),"i"(SYS_arch_prctl),"i"(ARCH_SET_FS)
  : "rcx","r11","rdx","cc","memory");
 if (restored) _exit(125);
 opts->retval=attr.test.retval;opts->duration=attr.test.duration;
 if (status) {errno=-status;return status;}
 return 0;
}
#define bpf_prog_test_run_opts fsbase_test_run
#include "../u-imports/write_closure_runner.c"
