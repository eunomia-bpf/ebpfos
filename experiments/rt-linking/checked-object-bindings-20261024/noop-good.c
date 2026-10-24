#include <linux/fs.h>
loff_t rt_noop_lseek_good(struct file *file, loff_t offset, int whence)
{
	return file->f_pos + 7;
}
