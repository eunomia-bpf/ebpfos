#include <linux/init.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/time64.h>
static int show(struct seq_file *m, void *unused)
{
 unsigned int i;
 for (i = 0; i < 1024; ++i) {
  unsigned int year = 1920 + (i * 17) % 512, month = 1 + (i * 7) % 12;
  unsigned int day = 1 + (i * 13) % 28, hour = (i * 19) % 24;
  unsigned int minute = (i * 23) % 60, second = (i * 29) % 61;
  seq_printf(m, "CASE %u %lld\n", i, (long long)mktime64(year, month, day, hour, minute, second));
 }
 return 0;
}
static int open_result(struct inode *inode, struct file *file) { return single_open(file, show, NULL); }
static const struct proc_ops operations = { .proc_open = open_result, .proc_read = seq_read,
 .proc_lseek = seq_lseek, .proc_release = single_release };
static int __init start(void) { return proc_create("p_native_six", 0444, NULL, &operations) ? 0 : -ENOMEM; }
/* This built-in is linked only into the diagnostic image. A separate C
 * object keeps this real six-argument call from being inlined at compilation. */
late_initcall(start);
