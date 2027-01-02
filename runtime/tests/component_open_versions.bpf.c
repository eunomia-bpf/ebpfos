// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef RESULT
#define RESULT 28
#endif
#ifdef LINUX_TABLE
__attribute__((__noinline__,optnone)) int bad_file_open(unsigned long inode,unsigned long file) {return -RESULT;}
SEC("component/bad_file_open") int changed_open(unsigned long *context) {return bad_file_open(0,0);}
struct {__uint(type,BPF_MAP_TYPE_OPERATIONS);__uint(key_size,4);__uint(value_size,1);__uint(max_entries,1);} bad_file_ops SEC(".maps");
#elif defined(PROXY_TABLE)
SEC("component.native/rt_open_proxy/component_open_fixture:rt_open_proxy") int original_proxy(unsigned long *context) {return 0;}
struct {__uint(type,BPF_MAP_TYPE_OPERATIONS);__uint(key_size,4);__uint(value_size,1);__uint(max_entries,1);} rt_open_proxy_ops SEC(".maps");
#else
__attribute__((__noinline__,optnone)) int rt_open_leaf(unsigned long inode,unsigned long file) {return -RESULT;}
SEC("component/rt_open_leaf") int changed_leaf(unsigned long *context) {return rt_open_leaf(0,0);}
struct {__uint(type,BPF_MAP_TYPE_OPERATIONS);__uint(key_size,4);__uint(value_size,1);__uint(max_entries,1);} rt_open_leaf_ops SEC(".maps");
#endif
char LICENSE[] SEC("license")="GPL";
