/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_BINPRM_COMPONENT_H
#define RT_BINPRM_COMPONENT_H
struct rt_binprm_request {
 unsigned long p,stack_limit;int argc,envc;
 unsigned long before_argmin,argmin;int status;unsigned hold,before,after;
};
struct rt_binprm_hold {unsigned long long entered,stop,timed_out;};
struct linux_binprm;
extern struct linux_binprm rt_binprm_owned;
extern volatile struct rt_binprm_hold rt_binprm_hold;
int rt_binprm_entry(struct rt_binprm_request *);
#endif
