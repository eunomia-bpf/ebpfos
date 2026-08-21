// SPDX-License-Identifier: GPL-2.0-only
#include "ebpfos_bpf.h"
#include "mvp-root.generated.h"

#define BPF_MAP_TYPE_ARRAY 2U
#define XDP_ABORTED 0
#define XDP_DROP 1
#define XDP_PASS 2
#define __uint(_name, _value) int (*_name)[_value]
#define __type(_name, _value) typeof(_value) *_name

struct xdp_md {
	__u32 data;
	__u32 data_end;
	__u32 data_meta;
	__u32 ingress_ifindex;
	__u32 rx_queue_index;
	__u32 egress_ifindex;
};

struct bpf_spin_lock {
	__u32 val;
};

struct ebpfos_mvp_root_map_value {
	struct bpf_spin_lock lock;
	__u32 reserved;
	struct ebpfos_mvp_root_state state;
	struct ebpfos_mvp_root_staged staged;
};

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, struct ebpfos_mvp_root_map_value);
} ebpfos_mvp_active_root SEC(".maps");

static void *(*const bpf_map_lookup_elem)(const void *map,
					 const void *key) = (void *)1;
#ifdef EBPFOS_MVP_ROOT_UNSAFE_MUTANT
/* Deliberately invalid test image: it makes the mixed-state oracle engage. */
#define root_lock(_lock) ((void)(_lock))
#define root_unlock(_lock) ((void)(_lock))
static __inline __attribute__((always_inline)) void mutation_window(void)
{
	__u32 delay;

#pragma clang loop unroll(disable)
	for (delay = 0; delay < 8192U; delay++)
		asm volatile("" : : "r"(delay) : "memory");
}
#else
static void (*const bpf_spin_lock)(struct bpf_spin_lock *lock) = (void *)93;
static void (*const bpf_spin_unlock)(struct bpf_spin_lock *lock) = (void *)94;
#define root_lock(_lock) bpf_spin_lock(_lock)
#define root_unlock(_lock) bpf_spin_unlock(_lock)
static __inline __attribute__((always_inline)) void mutation_window(void) { }
#endif

static __inline __attribute__((always_inline)) void
reply(struct ebpfos_mvp_root_transaction *request,
      const struct ebpfos_mvp_root_state *state, __u32 grant_state,
      __u32 result, __u32 error)
{
	request->observed = *state;
	request->grant_state = grant_state;
	request->result = result;
	request->error = error;
}

static __inline __attribute__((always_inline)) int
identity_matches(const struct ebpfos_mvp_root_staged *staged)
{
	return staged->descriptor[0] == EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_0 &&
	       staged->descriptor[1] == EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_1 &&
	       staged->descriptor[2] == EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_2 &&
	       staged->descriptor[3] == EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_3 &&
	       staged->matrix[0] == EBPFOS_MVP_ROOT_MATRIX_WORD_0 &&
	       staged->matrix[1] == EBPFOS_MVP_ROOT_MATRIX_WORD_1 &&
	       staged->matrix[2] == EBPFOS_MVP_ROOT_MATRIX_WORD_2 &&
	       staged->matrix[3] == EBPFOS_MVP_ROOT_MATRIX_WORD_3;
}

SEC("xdp/ebpfos_mvp_root_transaction")
int ebpfos_mvp_root_transaction(struct xdp_md *ctx)
{
	void *data = (void *)(unsigned long)ctx->data;
	void *data_end = (void *)(unsigned long)ctx->data_end;
	struct ebpfos_mvp_root_transaction *request = data;
	struct ebpfos_mvp_root_state current = {};
	struct ebpfos_mvp_root_state next = {};
	struct ebpfos_mvp_root_map_value *active;
	__u64 expected_epoch;
	__u64 target_epoch;
	__u64 target_authority;
	__u64 grant_id;
	__u32 role_count;
	__u32 action;
	__u32 key = 0;

	if ((void *)(request + 1) > data_end)
		return XDP_ABORTED;
	expected_epoch = request->expected_epoch;
	target_epoch = request->target_epoch;
	target_authority = request->target_authority;
	grant_id = request->grant_id;
	role_count = request->role_count;
	action = request->action;
	active = bpf_map_lookup_elem(&ebpfos_mvp_active_root, &key);
	if (!active)
		return XDP_ABORTED;
	root_lock(&active->lock);
	current = active->state;
	if (grant_id != active->staged.grant_id ||
	    active->staged.grant_state != EBPFOS_MVP_ROOT_GRANT_STAGED) {
		__u32 grant_state = active->staged.grant_state;

		root_unlock(&active->lock);
		reply(request, &current, grant_state,
		      EBPFOS_MVP_ROOT_RESULT_REJECTED, EBPFOS_MVP_ROOT_ERROR_GRANT);
		return XDP_DROP;
	}
	if (action != EBPFOS_MVP_ROOT_ACTION_PUBLISH) {
		active->staged.grant_state = EBPFOS_MVP_ROOT_GRANT_BURNED;
		root_unlock(&active->lock);
		reply(request, &current, EBPFOS_MVP_ROOT_GRANT_BURNED,
		      EBPFOS_MVP_ROOT_RESULT_REJECTED, EBPFOS_MVP_ROOT_ERROR_ACTION);
		return XDP_DROP;
	}
	if (target_authority != EBPFOS_MVP_ROOT_AUTHORITY_CEILING ||
	    target_authority & ~(active->state.authority | active->staged.authority)) {
		active->staged.grant_state = EBPFOS_MVP_ROOT_GRANT_BURNED;
		root_unlock(&active->lock);
		reply(request, &current, EBPFOS_MVP_ROOT_GRANT_BURNED,
		      EBPFOS_MVP_ROOT_RESULT_REJECTED, EBPFOS_MVP_ROOT_ERROR_AUTHORITY);
		return XDP_DROP;
	}
	if (role_count != EBPFOS_MVP_ROOT_ROLE_COUNT ||
	    active->staged.role_count != EBPFOS_MVP_ROOT_ROLE_COUNT ||
	    active->staged.admitted_roles != EBPFOS_MVP_ROOT_ROLE_COUNT ||
	    !identity_matches(&active->staged)) {
		active->staged.grant_state = EBPFOS_MVP_ROOT_GRANT_BURNED;
		root_unlock(&active->lock);
		reply(request, &current, EBPFOS_MVP_ROOT_GRANT_BURNED,
		      EBPFOS_MVP_ROOT_RESULT_REJECTED, EBPFOS_MVP_ROOT_ERROR_IDENTITY);
		return XDP_DROP;
	}
	if (expected_epoch != active->state.epoch || expected_epoch == ~0ULL ||
	    target_epoch != expected_epoch + 1) {
		active->staged.grant_state = EBPFOS_MVP_ROOT_GRANT_BURNED;
		root_unlock(&active->lock);
		reply(request, &current, EBPFOS_MVP_ROOT_GRANT_BURNED,
		      EBPFOS_MVP_ROOT_RESULT_REJECTED, EBPFOS_MVP_ROOT_ERROR_STALE);
		return XDP_DROP;
	}
	next.epoch = target_epoch;
	next.authority = target_authority;
	next.descriptor[0] = EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_0;
	next.descriptor[1] = EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_1;
	next.descriptor[2] = EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_2;
	next.descriptor[3] = EBPFOS_MVP_ROOT_DESCRIPTOR_WORD_3;
	next.matrix[0] = EBPFOS_MVP_ROOT_MATRIX_WORD_0;
	next.matrix[1] = EBPFOS_MVP_ROOT_MATRIX_WORD_1;
	next.matrix[2] = EBPFOS_MVP_ROOT_MATRIX_WORD_2;
	next.matrix[3] = EBPFOS_MVP_ROOT_MATRIX_WORD_3;
	next.role_count = EBPFOS_MVP_ROOT_ROLE_COUNT;
	active->state.authority = next.authority;
	active->state.descriptor[0] = next.descriptor[0];
	active->state.descriptor[1] = next.descriptor[1];
	active->state.descriptor[2] = next.descriptor[2];
	active->state.descriptor[3] = next.descriptor[3];
	mutation_window();
	active->state.matrix[0] = next.matrix[0];
	active->state.matrix[1] = next.matrix[1];
	active->state.matrix[2] = next.matrix[2];
	active->state.matrix[3] = next.matrix[3];
	active->state.role_count = next.role_count;
	active->staged.grant_state = EBPFOS_MVP_ROOT_GRANT_CONSUMED;
	/* The epoch store is the unique abstract linearization point.  All readers
	 * take this same lock and observe the entire state only after unlock. */
	active->state.epoch = next.epoch;
	root_unlock(&active->lock);
	reply(request, &next, EBPFOS_MVP_ROOT_GRANT_CONSUMED,
	      EBPFOS_MVP_ROOT_RESULT_PUBLISHED, EBPFOS_MVP_ROOT_ERROR_NONE);
	return XDP_PASS;
}

SEC("xdp/ebpfos_mvp_root_read")
int ebpfos_mvp_root_read(struct xdp_md *ctx)
{
	void *data = (void *)(unsigned long)ctx->data;
	void *data_end = (void *)(unsigned long)ctx->data_end;
	struct ebpfos_mvp_root_state *snapshot = data;
	struct ebpfos_mvp_root_map_value *active;
	__u32 key = 0;

	if ((void *)(snapshot + 1) > data_end)
		return XDP_ABORTED;
	active = bpf_map_lookup_elem(&ebpfos_mvp_active_root, &key);
	if (!active)
		return XDP_ABORTED;
	root_lock(&active->lock);
	*snapshot = active->state;
	root_unlock(&active->lock);
	return XDP_PASS;
}

char LICENSE[] SEC("license") = "GPL";
