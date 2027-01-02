// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef GETATTR
#define GETATTR 75 /* EOVERFLOW */
#endif
#ifndef SETATTR
#define SETATTR 27 /* EFBIG */
#endif
/* No native pointers are dereferenced or granted write authority. */
__attribute__((__noinline__,optnone))
int rt_component_getattr(unsigned long idmap, unsigned long path,
                         unsigned long stat, unsigned int mask, unsigned int flags)
{ return -GETATTR; }
__attribute__((__noinline__,optnone))
int rt_component_setattr(unsigned long idmap, unsigned long dentry,
                         unsigned long attributes)
{ return -SETATTR; }
SEC("component/rt_component_getattr") int load_getattr(unsigned long *context)
{ return rt_component_getattr(0,0,0,context[3],context[4]); }
SEC("component/rt_component_setattr") int load_setattr(unsigned long *context)
{ return rt_component_setattr(0,0,0); }
struct {
 __uint(type,BPF_MAP_TYPE_OPERATIONS);
 __uint(key_size,4);
 __uint(value_size,1);
 __uint(max_entries,1);
} rt_component_inode_ops SEC(".maps");
char LICENSE[] SEC("license") = "GPL";
