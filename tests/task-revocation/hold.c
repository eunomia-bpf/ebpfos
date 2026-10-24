// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/bpf.h>
#include <linux/delay.h>
static unsigned int entered;
module_param(entered,uint,0400);
__bpf_kfunc_start_defs();
__bpf_kfunc void bpf_test_task_revocation_hold(void)
{
 WRITE_ONCE(entered,1);
 msleep(1500);
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(hold_ids)
BTF_ID_FLAGS(func,bpf_test_task_revocation_hold,KF_SLEEPABLE)
BTF_KFUNCS_END(hold_ids)
static const struct btf_kfunc_id_set hold_set={.owner=THIS_MODULE,.set=&hold_ids};
static int __init start(void){return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&hold_set);}
static void __exit finish(void){}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
