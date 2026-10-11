/* SPDX-License-Identifier: GPL-2.0-only */
#include "field_authority.h"
#include <bpf/btf.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>

/* The load-test linker encodes the complete LLVM function name to avoid
 * source-debug-name collisions. Recover only its exact, injective encoding;
 * never match a source basename, prefix, component or another function.
 */
static int source_function_matches(const char *source, const char *loaded)
{
	static const char prefix[] = "__wk_btf_";
	static const char hex[] = "0123456789abcdef";

	if (!strcmp(source, loaded))
		return 1;
	if (strncmp(loaded, prefix, sizeof(prefix) - 1))
		return 0;
	loaded += sizeof(prefix) - 1;
	for (; *source; source++, loaded += 2) {
		unsigned char byte = (unsigned char)*source;

		if (!loaded[0] || !loaded[1] ||
		    loaded[0] != hex[byte >> 4] || loaded[1] != hex[byte & 15])
			return 0;
	}
	return !*loaded;
}

int ebpfos_bind_field_authority(const struct btf *types,
	const void *func_info, __u32 func_info_cnt, __u32 func_info_rec_size,
	const struct ebpfos_named_field_access *writes, size_t write_count,
	struct bpf_ebpfos_field_access *bound, size_t capacity, __u32 *bound_count)
{
	__u32 count = 0;

	if (!bound_count)
		return -EINVAL;
	*bound_count = 0;
	if (!types || !func_info || !func_info_cnt ||
	    func_info_rec_size < sizeof(struct bpf_func_info) ||
	    func_info_cnt > SIZE_MAX / func_info_rec_size ||
	    (write_count && (!writes || !bound)))
		return -EINVAL;
	for (size_t row = 0; row < write_count; row++) {
		const struct ebpfos_named_field_access *w = writes + row;
		__u32 owner = 0;
		int matches = 0;

		if (!w->function || !*w->function || !w->btf_id ||
		    !w->size || w->size > 8 || w->offset > UINT32_MAX - w->size)
			return -EINVAL;
		for (__u32 i = 0; i < func_info_cnt; i++) {
			struct bpf_func_info info;
			const struct btf_type *t;
			const char *name;

			memcpy(&info, (const char *)func_info + (size_t)i * func_info_rec_size,
			       sizeof(info));
			t = btf__type_by_id(types, info.type_id);
			if (!t || !btf_is_func(t))
				return -EINVAL;
			name = btf__name_by_offset(types, t->name_off);
			if (name && source_function_matches(w->function, name)) {
				owner = i;
				matches++;
			}
		}
		if (matches > 1)
			return -EINVAL;
		if (!matches)
			continue;
		if (count >= capacity || count == UINT32_MAX)
			return -E2BIG;
		bound[count++] = (struct bpf_ebpfos_field_access) {
			.btf_id = w->btf_id, .offset = w->offset,
			.size = w->size, .func_info_idx = owner,
		};
	}
	*bound_count = count;
	return 0;
}
