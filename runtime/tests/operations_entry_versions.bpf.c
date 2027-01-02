// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
/* Exports use scalar register bits and never dereference the native file. */
__attribute__((__noinline__,optnone)) long v_ops_seek(unsigned long file, long offset, int whence)
{ return offset + 3110; }
__attribute__((__noinline__,optnone)) long v_ops_ioctl(unsigned long file, unsigned int number, unsigned long argument)
{ return number + 3220; }
SEC("socket") int load_seek(unsigned long *context) { return v_ops_seek(0,context[1],context[2]); }
SEC("socket") int load_ioctl(unsigned long *context) { return v_ops_ioctl(0,context[1],context[2]); }
char LICENSE[] SEC("license") = "GPL";
