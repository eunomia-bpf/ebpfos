/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdio.h>
#include <stddef.h>
#include "signal_component.h"
int main(void){puts("type,field,offset,size");
#define S(t) printf(#t ",*,0,%zu\n",sizeof(struct t))
#define F(t,f) printf(#t "," #f ",%zu,%zu\n",offsetof(struct t,f),sizeof(((struct t *)0)->f))
S(rt_signal_storage);S(rt_signal_view);S(task_struct);S(signal_struct);S(pid);S(wait_opts);S(thread_info);S(sigpending);S(wait_queue_entry);
F(rt_signal_storage,task);F(rt_signal_storage,parent);F(rt_signal_storage,signal);F(rt_signal_storage,pids);F(rt_signal_storage,wait);F(rt_signal_storage,view);F(rt_signal_storage,marker);
F(task_struct,thread_info);F(task_struct,signal);F(task_struct,parent);F(task_struct,thread_pid);F(task_struct,pending);F(task_struct,blocked);F(task_struct,jobctl);
F(signal_struct,pids);F(signal_struct,shared_pending);F(wait_opts,wo_type);F(wait_opts,wo_flags);F(wait_opts,wo_pid);F(wait_opts,child_wait);F(wait_queue_entry,private);F(thread_info,flags);F(sigpending,signal);
return 0;}
