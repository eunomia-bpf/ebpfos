// SPDX-License-Identifier: GPL-2.0-only
// Counted guest only; never loaded in a pricing guest.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
const volatile __u32 slot=0;
struct key {__u32 pid,slot;};
struct input_counts {__u64 calls,read_errors,eligible_hints,changed_hints;};
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,1024);__type(key,struct key);__type(value,__u64);} calls SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,1024);__type(key,struct key);__type(value,struct input_counts);} inputs SEC(".maps");
struct pt_regs {unsigned long di,si,r10;} __attribute__((preserve_access_index));
SEC("fentry") int observe(void *context){
 struct key key={bpf_get_current_pid_tgid()>>32,slot};__u64 one=1,*n=bpf_map_lookup_elem(&calls,&key);
 if(n)__sync_fetch_and_add(n,1);else bpf_map_update_elem(&calls,&key,&one,BPF_NOEXIST);
 struct input_counts zero={},*count=bpf_map_lookup_elem(&inputs,&key);
 if(!count){bpf_map_update_elem(&inputs,&key,&zero,BPF_NOEXIST);count=bpf_map_lookup_elem(&inputs,&key);}if(!count)return 0;
 __sync_fetch_and_add(&count->calls,1);
 __u64 raw=0,addr=0,len=0,flags=0;
 if(bpf_get_func_arg(context,0,&raw)){__sync_fetch_and_add(&count->read_errors,1);return 0;}
 struct pt_regs *regs=(void*)raw;
 if(bpf_core_read(&addr,sizeof(addr),&regs->di)||bpf_core_read(&len,sizeof(len),&regs->si)||bpf_core_read(&flags,sizeof(flags),&regs->r10)){__sync_fetch_and_add(&count->read_errors,1);return 0;}
 if(!addr||(flags&(0x10|0x100000)))return 0;
 __sync_fetch_and_add(&count->eligible_hints,1);
 __u64 size=len>4096&&len<=2097152?len:4096;
 --size;size|=size>>1;size|=size>>2;size|=size>>4;size|=size>>8;size|=size>>16;size|=size>>32;++size;
 if(addr<=~0ULL-(size-1)&&((addr+size-1)&~(size-1))!=addr)__sync_fetch_and_add(&count->changed_hints,1);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
