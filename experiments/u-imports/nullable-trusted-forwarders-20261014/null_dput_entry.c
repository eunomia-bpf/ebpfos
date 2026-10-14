// SPDX-License-Identifier: GPL-2.0-only
// Load-only caller. NULL is accepted by Linux's original dput source check.
struct dentry;
extern void dput(struct dentry *);
__attribute__((section("syscall"),used)) int null_dput_entry(void *ctx)
{(void)ctx;dput((struct dentry *)0);return 0;}
char null_dput_license[] __attribute__((section("license"),used))="GPL";
