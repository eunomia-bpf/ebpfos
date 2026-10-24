// SPDX-License-Identifier: GPL-2.0-only
#include "native.h"
#define SEC(name) __attribute__((section(name), used))
#ifndef RT_DELTA
#define RT_DELTA 0
#endif
__attribute__((noinline)) loff_t noop_llseek(struct file *file __attribute__((btf_decl_tag("arg:nonnull"))), loff_t offset, int whence)
{
 return file->f_pos + RT_DELTA;
}
__attribute__((noinline)) int noop_fsync(struct file *file __attribute__((btf_decl_tag("arg:nonnull"))), loff_t start, loff_t end, int datasync)
{
#ifdef RT_WRITE
 file->f_pos = 17;
#endif
 return RT_DELTA;
}
#ifndef RT_SOURCE_ONLY
/* Only a verifier entry; file operations call the checked global directly. */
static struct file test_file;
SEC("socket") int entry(void *context)
{
 return noop_llseek(&test_file,0,0) + noop_fsync(&test_file,0,0,0);
}
char LICENSE[] SEC("license")="GPL";
#endif
