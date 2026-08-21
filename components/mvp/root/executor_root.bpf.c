// SPDX-License-Identifier: GPL-2.0-only
#include "ebpfos_bpf.h"
#include "executor-root.generated.h"

#define BPF_MAP_TYPE_ARRAY 2U
#define __uint(_name, _value) int (*_name)[_value]
#define __type(_name, _value) typeof(_value) *_name
#define __ksym __attribute__((section(".ksyms")))

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, struct ebpfos_executor_root_manifest);
} ebpfos_executor_root_manifest SEC(".maps");

static void *(*const bpf_map_lookup_elem)(const void *map,
					 const void *key) = (void *)1;

extern int bpf_ebpfos_executor_root_publish(const void *request, __u32 size) __ksym;
extern int bpf_ebpfos_executor_root_read(__u64 object_id, void *snapshot,
					__u32 size) __ksym;

SEC("syscall/ebpfos_executor_root_publish")
int ebpfos_executor_root_publish(struct ebpfos_executor_root_call *call)
{
	const struct ebpfos_executor_root_manifest *manifest;
	int error;
	__u32 key = 0;

	manifest = bpf_map_lookup_elem(&ebpfos_executor_root_manifest, &key);
	if (!manifest || manifest->version != EBPFOS_EXECUTOR_ROOT_ABI_VERSION)
		return -71;
	if (call->action == EBPFOS_EXECUTOR_ROOT_ACTION_READ)
		return bpf_ebpfos_executor_root_read(manifest->object_id,
						    &call->snapshot,
						    sizeof(call->snapshot));
	if (call->action != EBPFOS_EXECUTOR_ROOT_ACTION_PUBLISH || call->reserved)
		return -22;
	error = bpf_ebpfos_executor_root_publish(&call->request,
						 sizeof(call->request));
	if (error)
		return error;
	return bpf_ebpfos_executor_root_read(manifest->object_id, &call->snapshot,
					  sizeof(call->snapshot));
}

char LICENSE[] SEC("license") = "GPL";
