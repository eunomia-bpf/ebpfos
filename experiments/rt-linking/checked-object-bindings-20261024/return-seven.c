#include <linux/fs.h>
loff_t rt_null_lseek_a(struct file *file, loff_t offset, int orig)
{
	file->f_pos = 0; return 7;
}
