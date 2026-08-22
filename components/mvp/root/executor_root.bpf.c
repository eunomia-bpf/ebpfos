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

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, struct ebpfos_executor_import_manifest);
} ebpfos_executor_import_manifest SEC(".maps");

static void *(*const bpf_map_lookup_elem)(const void *map,
					 const void *key) = (void *)1;
static long (*const bpf_map_update_elem)(const void *map, const void *key,
					const void *value, __u64 flags) =
	(void *)2;

extern int bpf_ebpfos_executor_root_publish(const void *request, __u32 size) __ksym;
extern int bpf_ebpfos_executor_root_read(__u64 object_id, void *snapshot,
					__u32 size) __ksym;
extern int bpf_ebpfos_executor_root_call(void *call, __u32 size) __ksym;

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

SEC("syscall/ebpfos_executor_import_call")
int ebpfos_executor_import_call(struct ebpfos_executor_import_test_ctx *test)
{
	struct ebpfos_executor_import_manifest *manifest;
	__u32 key = 0;

	manifest = bpf_map_lookup_elem(&ebpfos_executor_import_manifest, &key);
	if (!manifest ||
	    manifest->version != EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION)
		return -71;
	if (test->action == EBPFOS_EXECUTOR_IMPORT_ACTION_READ)
		return bpf_ebpfos_executor_root_read(
			EBPFOS_EXECUTOR_ROOT_OBJECT_ID, &test->snapshot,
			sizeof(test->snapshot));
	if (test->action == EBPFOS_EXECUTOR_IMPORT_ACTION_PUBLISH)
		return bpf_ebpfos_executor_root_publish(
			&test->request, sizeof(test->request));
	if (test->action != EBPFOS_EXECUTOR_IMPORT_ACTION_CALL)
		return -22;
	return bpf_ebpfos_executor_root_call(
		&test->portal, sizeof(test->portal));
}

SEC("syscall/ebpfos_component_import_call")
int ebpfos_component_import_call(struct ebpfos_component_import_test_ctx *test)
{
	struct ebpfos_executor_import_manifest *manifest;
	__u32 key = 0;

	manifest = bpf_map_lookup_elem(&ebpfos_executor_import_manifest, &key);
	if (!manifest ||
	    manifest->version != EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION)
		return -71;
	if (test->action != EBPFOS_EXECUTOR_IMPORT_ACTION_CALL)
		return -22;
	return bpf_ebpfos_executor_root_call(&test->portal,
					     sizeof(test->portal));
}

/*
 * These sections are negative load images.  They are never admitted: one
 * attempts manifest mutation through a helper, and one attempts to turn a
 * provider into a recursive root caller.
 */
SEC("syscall/ebpfos_executor_import_mutating_helper")
int ebpfos_executor_import_mutating_helper(
	struct ebpfos_executor_import_test_ctx *test)
{
	struct ebpfos_executor_import_manifest *value;
	__u32 key = 0;

	(void)test;
	value = bpf_map_lookup_elem(&ebpfos_executor_import_manifest, &key);
	if (!value)
		return -2;
	return bpf_map_update_elem(&ebpfos_executor_import_manifest, &key,
				   value, 0);
}

SEC("syscall/ebpfos_executor_import_direct_store")
int ebpfos_executor_import_direct_store(
	struct ebpfos_executor_import_test_ctx *test)
{
	struct ebpfos_executor_import_manifest *value;
	__u32 key = 0;

	(void)test;
	value = bpf_map_lookup_elem(&ebpfos_executor_import_manifest, &key);
	if (!value)
		return -2;
	value->imports[0].role_type ^= 1;
	return 0;
}

SEC("syscall/ebpfos_executor_import_atomic_store")
int ebpfos_executor_import_atomic_store(
	struct ebpfos_executor_import_test_ctx *test)
{
	struct ebpfos_executor_import_manifest *value;
	__u32 key = 0;

	(void)test;
	value = bpf_map_lookup_elem(&ebpfos_executor_import_manifest, &key);
	if (!value)
		return -2;
	__sync_fetch_and_add(&value->imports[0].role_type, 1);
	return 0;
}

SEC("syscall/ebpfos_executor_import_unknown_map")
int ebpfos_executor_import_unknown_map(
	struct ebpfos_executor_import_test_ctx *test)
{
	const struct ebpfos_executor_import_manifest *imports;
	const struct ebpfos_executor_root_manifest *root;
	__u32 key = 0;

	(void)test;
	imports = bpf_map_lookup_elem(&ebpfos_executor_import_manifest, &key);
	root = bpf_map_lookup_elem(&ebpfos_executor_root_manifest, &key);
	return imports && root ? 0 : -2;
}

SEC("syscall/ebpfos_executor_provider_forbidden")
int ebpfos_executor_provider_forbidden(struct ebpfos_file_bpf_ctx *ctx)
{
	return bpf_ebpfos_executor_root_call(ctx, sizeof(*ctx));
}

char LICENSE[] SEC("license") = "GPL";
