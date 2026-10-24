#include <linux/fs.h>
loff_t rt_null_lseek_rcu(struct file *file, loff_t offset, int orig)
{
	rcu_read_lock(); file->f_pos = 0; rcu_read_unlock(); return 0;
}
