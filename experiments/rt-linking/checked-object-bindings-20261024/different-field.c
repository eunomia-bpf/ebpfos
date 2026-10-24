#include <linux/fs.h>
loff_t rt_null_lseek_field(struct file *file, loff_t offset, int orig)
{
	return file->f_flags = 0;
}
