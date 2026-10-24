#include <linux/fs.h>
loff_t rt_null_lseek_lock(struct file *file, loff_t offset, int orig)
{
	spin_lock(&file->f_lock); file->f_pos = 0; spin_unlock(&file->f_lock); return 0;
}
