// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

/* Entries retain their distinct kernel-defined argument contracts. */
SEC("syscall") int task_entry(unsigned long *arguments)
{
 return (unsigned int)arguments[0] + 7;
}
SEC("raw_tp/sys_enter") int raw_entry(struct bpf_raw_tracepoint_args *arguments)
{
 return (unsigned int)arguments->args[1] + 11;
}
SEC("fentry/vfs_getattr") int typed_entry(unsigned long *arguments)
{
 /* Slot zero is a native pointer. A partial read must keep rejecting. */
#ifdef BAD_CONTEXT
 return *(volatile unsigned char *)arguments;
#else
 (void)*(volatile unsigned long *)arguments;
 return 0;
#endif
}
__attribute__((noinline,optnone)) unsigned int nr_running(void) { return 1; }
SEC("component/nr_running") int native_entry(unsigned long *arguments)
{
 return nr_running();
}
/* This helper is verifier-eligible only in a sleepable context. The
 * tracing programs are load/clone/export controls and are never attached. */
static __always_inline int sleepable_context(unsigned long *arguments)
{
 unsigned long scratch=0;
 bpf_copy_from_user(&scratch,sizeof(scratch),(const void *)0);
#ifdef BAD_CONTEXT
 return *(volatile unsigned char *)arguments;
#else
 (void)*(volatile unsigned long *)arguments;
 return 0;
#endif
}
SEC("fmod_ret.s/__x64_sys_newfstatat") int sleepable_modify(unsigned long *arguments)
{
 return sleepable_context(arguments);
}
SEC("fsession.s/__x64_sys_newfstatat") int sleepable_session(unsigned long *arguments)
{
 return sleepable_context(arguments);
}
SEC("xdp") int packet_entry(struct xdp_md *context)
{
 unsigned char *data=(void *)(unsigned long)context->data;
#ifndef BAD_CONTEXT
 void *end=(void *)(unsigned long)context->data_end;
 if ((void *)(data+1)>end) return XDP_ABORTED;
#endif
 return data[0]==0x42 ? XDP_PASS : XDP_ABORTED;
}
SEC("socket") int socket_entry(struct __sk_buff *context)
{
#ifdef BAD_CONTEXT
 return *(volatile unsigned int *)((char *)context+sizeof(*context));
#else
 return context->len;
#endif
}
char LICENSE[] SEC("license") = "GPL";
