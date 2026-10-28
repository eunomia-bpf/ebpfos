// SPDX-License-Identifier: GPL-2.0-only
/* Observe real calls to the running kernel's bsearch, never a local copy. */
#include <linux/module.h>
#include <linux/bsearch.h>
#include <linux/seq_file.h>
#include <linux/ktime.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>

static const int values[] = {-50, -21, -8, -3, 0, 4, 19, 35, 76, 131, 1024};
static const int keys[] = {-51, -50, -21, -4, -3, 0, 1, 4, 35, 1024, 1025};
extern typeof(bsearch) image_source_bsearch;
static const void *const entries[] = {image_source_bsearch};
static const u8 offsets[] = {
#ifdef CONFIG_X86_KERNEL_IBT
 4
#else
 0
#endif
};
const void *const *const ebpfos_native_entry_functions = entries;
const u8 *const ebpfos_native_entry_offsets = offsets;
const u32 ebpfos_native_entry_function_count = ARRAY_SIZE(entries);
static int compare(const void *left, const void *right)
{
 int a = *(const int *)left, b = *(const int *)right;
 return (a > b) - (a < b);
}
static ssize_t sample(struct file *file, char __user *buffer, size_t length, loff_t *offset)
{
 char text[512], entry[65];unsigned char bytes[32];
 const int *expected[ARRAY_SIZE(keys)];
 u64 sum = 0, elapsed, start;unsigned calls = 0, failures = 0;
 if (*offset) return 0;
 /* Only the off-path observer reads text. No instrumentation or counter is
  * inserted into the source function's ordinary call path.
  */
 memcpy(bytes, (const void *)image_source_bsearch, sizeof(bytes));
 for (unsigned i = 0; i < sizeof(bytes); ++i) scnprintf(entry+i*2, 3, "%02x", bytes[i]);
 for (unsigned i = 0; i < ARRAY_SIZE(keys); ++i) {
  expected[i] = NULL;
  for (unsigned j = 0; j < ARRAY_SIZE(values); ++j)
   if (values[j] == keys[i]) expected[i] = &values[j];
 }
 start = ktime_get_ns();
 for (unsigned repeat = 0; repeat < 1024; ++repeat)
  for (unsigned i = 0; i < ARRAY_SIZE(keys); ++i) {
   const int *found = image_source_bsearch(&keys[i], values, ARRAY_SIZE(values), sizeof(values[0]), compare);
   if (found != expected[i]) ++failures;
   sum += found ? found - values + 1 : 0; ++calls;
  }
 elapsed = ktime_get_ns() - start;
 int size = scnprintf(text, sizeof(text), "%u,%u,%llu,%llu,%s\n", calls, failures,
                      (unsigned long long)sum, (unsigned long long)elapsed, entry);
 return simple_read_from_buffer(buffer, length, offset, text, size);
}
static const struct proc_ops operations = {.proc_read = sample};
static ssize_t sequence(struct file *file, char __user *buffer, size_t length, loff_t *offset)
{
 char text[512], entry[65], bytes[32], storage[8];
 struct seq_file seq = {.buf = storage, .size = sizeof(storage)};
 u64 sum = 0, start, elapsed;unsigned calls = 0, failures = 0;
 if (*offset) return 0;
 memcpy(bytes, (const void *)seq_putc, sizeof(bytes));
 for (unsigned i = 0; i < sizeof(bytes); ++i) scnprintf(entry+i*2, 3, "%02x", (u8)bytes[i]);
 start = ktime_get_ns();
 for (unsigned repeat = 0; repeat < 1024; ++repeat) {
  memset(storage, 0, sizeof(storage));seq.count = 0;
  for (unsigned i = 0; i < 11; ++i) {seq_putc(&seq, (char)(i*29));++calls;}
  if (seq.count != sizeof(storage)) ++failures;
  for (unsigned i = 0; i < sizeof(storage); ++i) {
   if ((u8)storage[i] != (u8)(i*29)) ++failures;
   sum += (u8)storage[i];
  }
 }
 elapsed = ktime_get_ns() - start;
 int size = scnprintf(text, sizeof(text), "%u,%u,%llu,%llu,%s\n", calls, failures,
                      (unsigned long long)sum, (unsigned long long)elapsed, entry);
 return simple_read_from_buffer(buffer, length, offset, text, size);
}
static const struct proc_ops sequence_ops = {.proc_read = sequence};
static int __init start(void)
{
 if (!proc_create("wk_source_probe", 0400, NULL, &operations)) return -ENOMEM;
 if (!proc_create("wk_source_seq", 0400, NULL, &sequence_ops)) {
  remove_proc_entry("wk_source_probe", NULL);return -ENOMEM;
 }
 return 0;
}
static void __exit stop(void)
{ remove_proc_entry("wk_source_probe", NULL);remove_proc_entry("wk_source_seq", NULL); }
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Linux source entry-link execution observer");
