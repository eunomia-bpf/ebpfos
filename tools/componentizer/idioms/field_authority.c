/* SPDX-License-Identifier: GPL-2.0-only */
#include "field_authority.h"
#include <bpf/btf.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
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

	*bound_count = 0;
	for (size_t row = 0; row < write_count; row++) {
		const struct ebpfos_named_field_access *w = writes + row;
		__u32 owner = 0;
		int matches = 0;

		for (__u32 i = 0; i < func_info_cnt; i++) {
			struct bpf_func_info info;
			const struct btf_type *t;
			const char *name;

			memcpy(&info, (const char *)func_info + (size_t)i * func_info_rec_size,
			       sizeof(info));
			t = btf__type_by_id(types, info.type_id);
			name = btf__name_by_offset(types, t->name_off);
			if (name && source_function_matches(w->function, name)) {
				owner = i;
				matches++;
			}
		}
		if (!matches)
			continue;
		bound[count++] = (struct bpf_ebpfos_field_access) {
			.btf_id = w->btf_id, .offset = w->offset,
			.size = w->size, .func_info_idx = owner,
		};
	}
	*bound_count = count;
	return 0;
}

int ebpfos_array_write_request(const struct btf *image, __u32 root, const char *path,
	const char *function, __u32 at, __u32 size, struct ebpfos_named_field_access *out)
{
	const struct btf_type *type = btf__type_by_id(image, root);
	uint64_t offset = 0;

	if (!type || !btf_is_struct(type) || !size || size > 8 || (size & (size - 1)))
		return -EINVAL;
	for (;;) {
		const char *dot = strchr(path, '.');
		size_t length = dot ? (size_t)(dot - path) : strlen(path);
		const struct btf_member *member = NULL;
		unsigned bits = 0;

		if (!length || !type || !btf_is_struct(type))
			return -EINVAL;
		for (unsigned i = 0; i < btf_vlen(type); ++i) {
			const struct btf_member *m = btf_members(type) + i;
			const char *name = btf__name_by_offset(image, m->name_off);

			if (!name || strlen(name) != length || memcmp(path, name, length))
				continue;
			bits = btf_member_bit_offset(type, i);
			if (member || bits % 8 || btf_member_bitfield_size(type, i))
				return -EINVAL;
			member = m;
		}
		if (!member)
			return -ENOENT;
		int64_t bytes = btf__resolve_size(image, member->type);
		if (bytes <= 0 || bits / 8 + bytes > type->size)
			return -EINVAL;
		offset += bits / 8;
		type = btf__type_by_id(image, btf__resolve_type(image, member->type));
		if (!dot)
			break;
		path = dot + 1;
	}
	if (!type || !btf_is_array(type))
		return -EINVAL;
	const struct btf_array *array = btf_array(type);
	const struct btf_type *elem = btf__type_by_id(image, btf__resolve_type(image, array->type));

	if (!elem || !btf_is_int(elem) || !elem->size || btf_int_offset(elem) ||
	    btf_int_bits(elem) != elem->size * 8 || at / elem->size >= array->nelems ||
	    size > elem->size - at % elem->size || offset + at > UINT32_MAX)
		return -EINVAL;
	*out = (struct ebpfos_named_field_access){function, root, offset + at, size};
	return 0;
}

static int whole_integer_member(const struct btf *image, const struct btf_type *root,
	__u32 offset, __u32 size)
{
	for (unsigned i = 0; i < btf_vlen(root); ++i) {
		const struct btf_member *m = btf_members(root) + i;
		const struct btf_type *leaf;

		if (!m->name_off || btf_member_bit_offset(root, i) != offset * 8 ||
		    btf_member_bitfield_size(root, i))
			continue;
		leaf = btf__type_by_id(image, btf__resolve_type(image, m->type));
		return leaf && btf_is_int(leaf) && leaf->size == size &&
		       !btf_int_offset(leaf) && btf_int_bits(leaf) == 8 * size;
	}
	return 0;
}

/* A bound operation can preserve a caller-saved register. Only the
 * running image supplies this contract. Ambiguous tags do not qualify.
 */
static int preserves_base(const struct btf *image, const struct bpf_insn *call, int reg)
{
	static const char prefix[] = "bpf_kop_preserved_regs:";
	const struct btf_type *fn = btf__type_by_id(image, call->imm);
	const char *mask = NULL;
	char *end;

	if (call->src_reg != BPF_PSEUDO_KOP_CALL || !fn || !btf_is_func(fn) ||
	    strncmp(btf__name_by_offset(image, fn->name_off), "bpf_ebpfos_kop_", sizeof("bpf_ebpfos_kop_") - 1))
		return 0;
	for (__u32 i = 1; i < btf__type_cnt(image); ++i) {
		const struct btf_type *tag = btf__type_by_id(image, i);
		if (!btf_is_decl_tag(tag) || tag->type != (__u32)call->imm ||
		    btf_decl_tag(tag)->component_idx != -1)
			continue;
		const char *name = btf__name_by_offset(image, tag->name_off);
		if (strncmp(name, prefix, sizeof(prefix) - 1))
			continue;
		if (mask)
			return 0;
		mask = name + sizeof(prefix) - 1;
	}
	if (!mask || *mask < '0' || *mask > '9')
		return 0;
	unsigned long bits = strtoul(mask, &end, 10);
	return !*end && !(bits & ~0x3eUL) && (bits & (1U << reg));
}

static int append_slice(struct ebpfos_named_field_access *out, size_t capacity,
			__u32 *n, const struct ebpfos_named_field_access *row)
{
	for (__u32 j = 0; j < *n; ++j)
		if (out[j].offset == row->offset && out[j].size == row->size)
			return 0;
	if (*n == capacity)
		return -ENOSPC;
	out[(*n)++] = *row;
	return 0;
}

int ebpfos_callback_writes(const struct btf *image, __u32 root, const char *path,
	const char *function, const struct bpf_insn *code, size_t count,
	struct ebpfos_named_field_access *out, size_t capacity, __u32 *used)
{
	const struct btf_type *record = btf__type_by_id(image, root);
	struct ebpfos_named_field_access first = {};
	__u32 n = 0;
	int base = -1;

	*used = 0;
	if (!record || !btf_is_struct(record))
		return -EINVAL;
	if (path) {
		int err = ebpfos_array_write_request(image, root, path, function, 0, 1, &first);

		if (err)
			return err;
	}

	/* Require a single definition of the object register. Before the
	 * context load a conditional may only skip directly to an exit.
	 * The kernel checks the actual owner and destination independently.
	 */
	for (size_t i = 0; i < count; ++i) {
		const struct bpf_insn *insn = code + i;
		int cls = BPF_CLASS(insn->code);
		int reg = base < 0 ? BPF_REG_1 : base;

		if (base < 0 && insn->code == (BPF_LDX | BPF_MEM | BPF_DW) &&
		    insn->src_reg == BPF_REG_1 && !insn->off) {
			base = insn->dst_reg;
			continue;
		}
		if (cls == BPF_JMP || cls == BPF_JMP32) {
			int op = BPF_OP(insn->code);

			if (op == BPF_CALL) {
				if (insn->src_reg == BPF_PSEUDO_CALL ||
				    (reg <= BPF_REG_5 && !preserves_base(image, insn, reg)))
					return -EOPNOTSUPP;
			} else if (op != BPF_EXIT) {
				if (insn->off < 0 || (cls == BPF_JMP32 && op == BPF_JA))
					return -EOPNOTSUPP;
				if (base < 0 && (i + 1 + insn->off >= count ||
				    code[i + 1 + insn->off].code != (BPF_JMP | BPF_EXIT)))
					return -EOPNOTSUPP;
			}
			continue;
		}
		if (cls != BPF_ST && cls != BPF_STX) {
			if (insn->dst_reg == reg)
				return -EOPNOTSUPP;
			if (insn->code == (BPF_LD | BPF_DW | BPF_IMM))
				++i;
			continue;
		}
		if (BPF_MODE(insn->code) != BPF_MEM)
			return -EOPNOTSUPP;
		if (insn->dst_reg != base || insn->off < 0)
			continue;
		__u32 size;
		switch (BPF_SIZE(insn->code)) {
		case BPF_B: size = 1; break;
		case BPF_H: size = 2; break;
		case BPF_W: size = 4; break;
		default: size = 8; break;
		}
		__u32 off = insn->off;
		struct ebpfos_named_field_access row = {function, root, off, size};

		if (!whole_integer_member(image, record, off, size) &&
		    (!path || off < first.offset || ebpfos_array_write_request(image, root,
					path, function, off - first.offset, size, &row)))
			continue;
		if (append_slice(out, capacity, &n, &row))
			return -ENOSPC;
	}
	*used = n;
	return 0;
}

/* The per-CPU arithmetic ABI packs a byte displacement followed by
 * a flag selector. Only the image descriptor supplies the store width.
 */
static unsigned area_arithmetic_size(const char *name)
{
	static const char prefix[] = "bpf_ebpfos_kop_percpu_area_";
	static const char *const ops[] = { "add", "sub", "inc", "dec", "and", "or", "xor" };

	if (strncmp(name, prefix, sizeof(prefix) - 1))
		return 0;
	name += sizeof(prefix) - 1;
	for (size_t i = 0; i < sizeof(ops) / sizeof(ops[0]); i++) {
		size_t len = strlen(ops[i]);
		if (strncmp(name, ops[i], len))
			continue;
		name += len;
		return !strcmp(name, "8") ? 1 : !strcmp(name, "16") ? 2 :
		       !strcmp(name, "32") ? 4 : !strcmp(name, "64") ? 8 : 0;
	}
	return 0;
}

int ebpfos_percpu_array_writes(const struct btf *image, __u32 root, const char *path,
	const char *function, const struct bpf_insn *code, size_t count,
	struct ebpfos_named_field_access *out, size_t capacity, __u32 *used)
{
	struct ebpfos_named_field_access first;
	int err = ebpfos_array_write_request(image, root, path, function, 0, 1, &first);
	__u32 n = 0;

	*used = 0;
	if (err)
		return err;
	for (size_t i = 0; i < count; ++i) {
		const struct bpf_insn *call = code + i;
		if (call->code != (BPF_JMP | BPF_CALL) || call->src_reg != BPF_PSEUDO_KOP_CALL)
			continue;
		const struct btf_type *fn = btf__type_by_id(image, call->imm);
		if (!fn || !btf_is_func(fn))
			return -EINVAL;
		unsigned size = area_arithmetic_size(btf__name_by_offset(image, fn->name_off));
		if (!size)
			continue;
		if (!i || call[-1].code != (BPF_ALU64 | BPF_MOV | BPF_K) ||
		    call[-1].src_reg != BPF_PSEUDO_KOP_SIDECAR)
			return -EINVAL;
		const struct bpf_insn *side = call - 1;
		uint64_t payload = side->dst_reg | ((uint64_t)(__u16)side->off << 4) |
				   ((uint64_t)(__u32)side->imm << 20);
		__u32 off = payload & 0xffffff;
		if ((payload >> 24) > 2 || off < first.offset)
			return -EINVAL;
		struct ebpfos_named_field_access row;
		err = ebpfos_array_write_request(image, root, path, function,
						off - first.offset, size, &row);
		if (err)
			return err;
		if (append_slice(out, capacity, &n, &row))
			return -ENOSPC;
	}
	*used = n;
	return 0;
}
