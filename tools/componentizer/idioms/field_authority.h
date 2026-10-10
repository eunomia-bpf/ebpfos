/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_FIELD_AUTHORITY_H
#define EBPFOS_FIELD_AUTHORITY_H
#include <stddef.h>
#include <linux/bpf.h>
struct btf;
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
int ebpfos_bind_field_authority(const struct btf *types,
	const void *func_info, __u32 func_info_cnt, __u32 func_info_rec_size,
	const struct ebpfos_named_field_access *writes, size_t write_count,
	struct bpf_ebpfos_field_access *bound, size_t capacity, __u32 *bound_count);
#ifdef __cplusplus
}
#endif
#endif
