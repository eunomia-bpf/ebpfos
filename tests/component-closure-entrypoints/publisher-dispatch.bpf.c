// SPDX-License-Identifier: GPL-2.0
/*
 * Publisher for a component package with several roles.
 *
 * The publish request is a 40-byte header followed by one 16-byte role record
 * per published role, so the exact size depends on the package.  The caller
 * built that request from the same manifest this publisher reads, and the
 * kernel re-reads the role count from the request header, so the publisher
 * forwards the package's own size rather than a size fixed for one role.
 *
 * EBPFOS_PUBLISH_ROLE_COUNT is the package's role count, supplied by the
 * package build and identical to the value the descriptor declares as its
 * context size.  Keeping them derived from one number is what makes the
 * verifier's bound on the request pointer exact instead of guessed.
 */
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
#define __ksym __attribute__((section(".ksyms")))
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;

#ifndef EBPFOS_PUBLISH_ROLE_COUNT
#error "EBPFOS_PUBLISH_ROLE_COUNT must be the package's role count"
#endif

#define EBPFOS_PUBLISH_HEADER_BYTES 40U
#define EBPFOS_PUBLISH_ROLE_BYTES 16U
#define EBPFOS_PUBLISH_REQUEST_BYTES \
	(EBPFOS_PUBLISH_HEADER_BYTES + EBPFOS_PUBLISH_ROLE_COUNT * EBPFOS_PUBLISH_ROLE_BYTES)

struct role {
	u64 role_type, provider_type_id, schema, authority;
	u8 content_digest[32], contract_digest[32];
};

struct manifest {
	u32 version, role_count;
	u64 object_id, authority_ceiling;
	struct role roles[64];
	u8 platform_digest[32];
};

struct {
	__uint(type, 2);
	__uint(max_entries, 1);
	__type(key, u32);
	__type(value, struct manifest);
} ebpfos_executor_root_manifest SEC(".maps");

static void *(*const map_lookup)(const void *, const void *) = (void *)1;
extern int bpf_ebpfos_executor_root_publish(const void *request, u32 size) __ksym;

SEC("syscall/ebpfos_executor_root_publish")
int dispatch_publisher(void *request)
{
	u32 key = 0;
	const struct manifest *manifest = map_lookup(&ebpfos_executor_root_manifest,
						    &key);

	/*
	 * The refused manifest is a routing mismatch, not a policy: the request
	 * the caller built describes a different role set than the frozen one.
	 */
	if (!manifest || manifest->version != 1 ||
	    manifest->role_count != EBPFOS_PUBLISH_ROLE_COUNT)
		return -71;
	return bpf_ebpfos_executor_root_publish(request,
						EBPFOS_PUBLISH_REQUEST_BYTES);
}

char LICENSE[] SEC("license") = "GPL";
