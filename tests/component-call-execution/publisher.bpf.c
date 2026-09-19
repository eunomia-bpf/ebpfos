// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
#define __ksym __attribute__((section(".ksyms")))
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
struct role { u64 role_type, provider_type_id, schema, authority;
	u8 content_digest[32], contract_digest[32]; };
struct manifest { u32 version, role_count; u64 object_id, authority_ceiling;
	struct role roles[64]; u8 platform_digest[32]; };
struct { __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
	__type(value, struct manifest); } ebpfos_executor_root_manifest SEC(".maps");
static void *(*const map_lookup)(const void *, const void *) = (void *)1;
extern int bpf_ebpfos_executor_root_publish(const void *request, u32 size) __ksym;

SEC("syscall/ebpfos_executor_root_publish")
int component_publisher(void *request)
{
	u32 key = 0;
	const struct manifest *manifest = map_lookup(&ebpfos_executor_root_manifest, &key);

	if (!manifest || manifest->version != 1)
		return -71;
	return bpf_ebpfos_executor_root_publish(request, 56);
}
char LICENSE[] SEC("license") = "GPL";
