// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic writer for the original kernel cell; never part of a version. */
#include <linux/module.h>
#include <linux/jiffies.h>
#include <linux/kernel.h>
extern int __ebpfos_native_import_sched_rr_timeslice;
static unsigned int milliseconds;
static int set_interval(const char *text,const struct kernel_param *parameter)
{
 unsigned int value;int error=kstrtouint(text,0,&value);
 if (error) return error;
 if (!value || value>1000) return -EINVAL;
 WRITE_ONCE(__ebpfos_native_import_sched_rr_timeslice,msecs_to_jiffies(value));
 *(unsigned int *)parameter->arg=value;return 0;
}
static const struct kernel_param_ops interval_ops={.set=set_interval,.get=param_get_uint};
module_param_cb(milliseconds,&interval_ops,&milliseconds,0600);
static int __init start(void){return 0;}
static void __exit finish(void){}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
