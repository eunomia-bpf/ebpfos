// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/types.h>
struct epoch_record { u64 left, right; };
struct epoch_record epoch_records[8];
DEFINE_MUTEX(epoch_mutex);
extern u64 epoch_read_old(unsigned int);
extern void epoch_write_old(unsigned int,u64);
static int __init epoch_oracle_init(void)
{
 unsigned int i;
 for(i=0;i<8;++i)epoch_records[i]=(struct epoch_record){11+i,7+i};
 for(i=0;i<8;++i)pr_info("layout-oracle,initial,%u,%llu\n",i,epoch_read_old(i));
 for(i=0;i<8;++i)epoch_write_old(i,13);
 for(i=0;i<8;++i)pr_info("layout-oracle,progress,%u,%llu\n",i,epoch_read_old(i));
 return 0;
}
static void __exit epoch_oracle_exit(void) {}
module_init(epoch_oracle_init);
module_exit(epoch_oracle_exit);
MODULE_LICENSE("GPL");
