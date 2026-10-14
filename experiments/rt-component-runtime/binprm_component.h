/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_BINPRM_COMPONENT_H
#define RT_BINPRM_COMPONENT_H
#ifdef RT_BINPRM_OBJECTS
#define RT_BINPRM_MIGRATION_COUNT 3
#else
#define RT_BINPRM_MIGRATION_COUNT 1
#endif
struct rt_binprm_request {
 unsigned long p,stack_limit;int argc,envc;
 unsigned long before_argmin,argmin;int status;unsigned hold,before,after;
#ifdef RT_BINPRM_OBJECTS
 unsigned object;
#endif
};
struct rt_binprm_hold {unsigned long long entered,stop,timed_out;};
struct linux_binprm;
extern struct linux_binprm rt_binprm_owned;
extern volatile struct rt_binprm_hold rt_binprm_hold;
int rt_binprm_entry(struct rt_binprm_request *);
#endif
