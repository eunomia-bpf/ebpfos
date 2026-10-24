#include <linux/fs.h>
loff_t rt_null_lseek_ref(struct file *file, loff_t offset, int orig)
{
	get_file(file); return file->f_pos = 0;
}
