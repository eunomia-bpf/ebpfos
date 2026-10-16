#include <linux/init.h>
#include <linux/printk.h>
#include <linux/kallsyms.h>
#include <linux/types.h>
bool ebpfos_checked_function(u64,u64);
bool ebpfos_checked_function_destructive(u64,u64);
static int __init p_dispatch_effect_probe(void) {
 const char *names[]={"ktime_get_real_ts64_mg","ktime_get_coarse_real_ts64_mg","int_sqrt"};
 for(unsigned i=0;i<3;i++){
  unsigned long p=kallsyms_lookup_name(names[i]);
  pr_info("P_DISPATCH_EFFECT,%s,%d,%d,%d,%d\n",names[i],!!p,ebpfos_checked_function(p,p),ebpfos_checked_function_destructive(p,p),ebpfos_checked_function_destructive(0,p));
 }
 return 0;
}
late_initcall(p_dispatch_effect_probe);
