// SPDX-License-Identifier: GPL-2.0-only
// Generic fixed-interior argument protocol, with a live stock-helper producer.
typedef unsigned long word;
typedef unsigned int u32;
struct task_struct { unsigned char opaque; };
#ifdef WRONG_PARENT
struct vm_area_struct { unsigned char opaque; };
#define RECEIVER struct vm_area_struct
#else
#define RECEIVER struct task_struct
#endif
struct input { word argument[5],result; };
#ifndef TGID_OFFSET
#error TGID_OFFSET must come from the matching image BTF
#endif
#ifndef CALL_OFFSET
#define CALL_OFFSET 8
#endif
#ifdef __BPF__
char control_license[] __attribute__((section("license"),used))="GPL";
static struct task_struct *(*const current_task_btf)(void)=(void *)158;
static word (*const current_pid_tgid)(void)=(void *)14;
#define CURRENT_TASK() current_task_btf()
#ifdef SCALAR_RECEIVER
#undef CURRENT_TASK
#define CURRENT_TASK() ((struct task_struct *)8)
#endif
#ifdef CONTEXT_RECEIVER
#undef CURRENT_TASK
#define CURRENT_TASK() ((struct task_struct *)input)
#endif
#define PID_ORACLE() (current_pid_tgid()>>32)
#else
#include <unistd.h>
// In the guest's initial PID namespace, native getpid supplies the current
// task's group ID through the original Linux syscall implementation.
#define CURRENT_TASK() ((struct task_struct *)0)
#define PID_ORACLE() ((word)getpid())
#endif
__attribute__((noinline)) word read_task_offset(
    RECEIVER *member __attribute__((btf_decl_tag("arg:trusted"),
                                               btf_decl_tag("arg:offset:8")))) {
#ifdef __BPF__
  return *(volatile u32 *)((char *)member-8+TGID_OFFSET);
#else
  return (word)getpid();
#endif
}
__attribute__((section("syscall"),noinline)) int __v_scalar_driver(struct input *input) {
  word value=read_task_offset((void *)((char *)CURRENT_TASK()+CALL_OFFSET));
  word equal=value==PID_ORACLE();
  input->result=(input->argument[0]*0x9e3779b97f4a7c15UL)^input->argument[1]^input->argument[2]^equal;
  input->argument[4]=equal;
  return 0;
}
