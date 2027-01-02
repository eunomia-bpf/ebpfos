/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
typedef unsigned long pc_word;
struct pc_cookie {pc_word magic,inverse;};
#ifdef PC_VMLINUX
#ifndef PC_NATIVE
struct timespec64 {
#if PC_NEW
 long tv_nsec;long long tv_sec;
#else
 long long tv_sec;long tv_nsec;
#endif
};
#endif
#define PC_PAYLOAD struct timespec64
#define PC_VALUE tv_sec
#define PC_OTHER tv_nsec
#else
struct pc_object {
#if PC_NEW
 struct pc_cookie cookie;pc_word other;pc_word *owner;pc_word value;
#else
 pc_word value;pc_word *owner;struct pc_cookie cookie;pc_word other;
#endif
};
#define PC_PAYLOAD struct pc_object
#define PC_VALUE value
#define PC_OTHER other
#endif
#ifndef PC_RULE_NEW
#define PC_RULE_NEW PC_NEW
#endif
#ifndef PC_ARGUMENT
#define PC_ARGUMENT
#endif
PC_ENTRY pc_word rt_pointer_core(const PC_PAYLOAD *object PC_ARGUMENT,pc_word x)
{
#ifdef PC_POINTER_READ
 pc_word retained=(object->owner!=0);
#else
 pc_word retained=0;
#endif
#if PC_RULE_NEW
 return object->PC_VALUE+x+3*object->PC_OTHER+retained;
#else
 return object->PC_VALUE+x+object->PC_OTHER+retained;
#endif
}
