// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef GETOPT
#define GETOPT 75
#endif
#ifndef SHUTDOWN
#define SHUTDOWN 27
#endif
/* The scalar fixtures ignore pointer bits; cleanup remains native and staged. */
__attribute__((__noinline__,optnone))
int rt_component_getsockopt(unsigned long socket, int level, int option,
                           unsigned long value, unsigned long length)
{ return -GETOPT; }
__attribute__((__noinline__,optnone))
int rt_component_shutdown(unsigned long socket, int how) { return -SHUTDOWN; }
SEC("component/rt_component_getsockopt") int load_getopt(unsigned long *context)
{ return rt_component_getsockopt(0,context[1],context[2],0,0); }
SEC("component/rt_component_shutdown") int load_shutdown(unsigned long *context)
{ return rt_component_shutdown(0,context[1]); }
SEC("component.native/rt_component_socket_release/component_socket_fixture:rt_component_socket_release")
int native_release(unsigned long *context) { return -777; }
struct {
 __uint(type,BPF_MAP_TYPE_OPERATIONS);
 __uint(key_size,4);
 __uint(value_size,1);
 __uint(max_entries,1);
} rt_component_socket_ops SEC(".maps");
char LICENSE[] SEC("license") = "GPL";
