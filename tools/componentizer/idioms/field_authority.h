/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_FIELD_AUTHORITY_H
#define EBPFOS_FIELD_AUTHORITY_H
#include <stddef.h>
#include <linux/bpf.h>
struct btf;
struct bpf_prog_load_opts;
struct ebpfos_field_authority;
struct ebpfos_named_field_access {
	const char *function;
	__u32 btf_id, offset, size;
};
/* Bind compiler write-set rows to the final libbpf func_info order, before
 * BPF_PROG_LOAD. A function may use only its own rows. Rows for functions
 * absent from this program grant nothing. No instruction/type is changed.
 */
#ifdef __cplusplus
extern "C" {
#endif
/* Resolve a slice of an embedded integer array against the loading image.
 * The result is a request, subject to owner binding and kernel policy.
 */
int ebpfos_array_write_request(const struct btf *image, __u32 root, const char *path,
	const char *function, __u32 at, __u32 size, struct ebpfos_named_field_access *out);
/* Request slices for per-CPU arithmetic through one resident array.
 * The kernel must still establish the pointer owner and validate each access.
 */
int ebpfos_percpu_array_writes(const struct btf *image, __u32 root, const char *path,
	const char *function, const struct bpf_insn *code, size_t count,
	struct ebpfos_named_field_access *out, size_t capacity, __u32 *used);
/* Direct stores through the first context slot of a single inlined callback.
 * Request whole integer members of the resident root and, if supplied,
 * slices of one named array. The kernel checks each store independently.
 */
int ebpfos_callback_writes(const struct btf *image, __u32 root, const char *path,
	const char *function, const struct bpf_insn *code, size_t count,
	struct ebpfos_named_field_access *out, size_t capacity, __u32 *used);
int ebpfos_bind_field_authority(const struct btf *types,
	const void *func_info, __u32 func_info_cnt, __u32 func_info_rec_size,
	const struct ebpfos_named_field_access *writes, size_t write_count,
	struct bpf_ebpfos_field_access *bound, size_t capacity, __u32 *bound_count);
/* Own a compiler load-table. Destroy after bpf_object__load; call prepare
 * from libbpf's prog_prepare_load_fn with the object's final BTF.
 * It opts into the L1 component interface, never a stock-verifier fallback.
 */
int ebpfos_field_authority_open(const char *path,
	struct ebpfos_field_authority **authority);
int ebpfos_field_authority_prepare(const struct btf *types,
	struct bpf_prog_load_opts *opts, struct ebpfos_field_authority *authority);
void ebpfos_field_authority_close(struct ebpfos_field_authority *authority);
#ifdef __cplusplus
}
#endif
#endif
