// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef SEEK
#define SEEK 110
#endif
#ifndef IOCTL
#define IOCTL 220
#endif
/* Native file bits are ignored. No pointer access is granted by this fixture. */
__attribute__((__noinline__,optnone)) long rt_component_seek(unsigned long file,long offset,int whence) {return offset+SEEK;}
__attribute__((__noinline__,optnone)) long rt_component_ioctl(unsigned long file,unsigned int number,unsigned long argument) {return number+IOCTL;}
SEC("component/rt_component_seek") int load_seek(unsigned long *context) {return rt_component_seek(0,context[1],context[2]);}
SEC("component/rt_component_ioctl") int load_ioctl(unsigned long *context) {return rt_component_ioctl(0,context[1],context[2]);}
/* Marker for one table. Its value layout is resolved from native BTF at load. */
struct {
 __uint(type,BPF_MAP_TYPE_OPERATIONS);
 __uint(key_size,4);
 __uint(value_size,1);
 __uint(max_entries,1);
} rt_component_file_ops SEC(".maps");
char LICENSE[] SEC("license") = "GPL";
