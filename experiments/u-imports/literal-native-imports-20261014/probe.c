// SPDX-License-Identifier: GPL-2.0-only
// Test-only ordinary kfunc; production registrations are unchanged.
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf_ids.h>
static bool oracle;
module_param(oracle, bool, 0400);
__bpf_kfunc_start_defs();
__bpf_kfunc unsigned long __u_literal___mix(unsigned long left, unsigned long right)
{
 return ((left << 7) | (left >> 57)) + right * 0x9e3779b97f4a7c15UL;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(literal_ids)
BTF_ID_FLAGS(func, __u_literal___mix)
BTF_KFUNCS_END(literal_ids)
static const struct btf_kfunc_id_set literal_set = {.owner=THIS_MODULE,.set=&literal_ids};
static int __init start(void)
{
 unsigned int i; int rc=register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&literal_set);
 if(rc)return rc;
 if(oracle)for(i=0;i<2048;++i){
  unsigned long left=i*0xd1342543de82ef95UL;
  unsigned long right=~(i*0xa24baed4963ee407UL);
  pr_info("RESULT,%u,%lu,%lu,%lu\n",i,left,right,__u_literal___mix(left,right));
 }
 return 0;
}
static void __exit stop(void){}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native import spelling control");
