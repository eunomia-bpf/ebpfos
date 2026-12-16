/* SPDX-License-Identifier: GPL-2.0-only */
/* Host checks for ownership binding, not verifier admission. */
#include "field_authority.h"
#include <bpf/btf.h>
#include <assert.h>
#include <errno.h>
#include <stdio.h>

int main(void)
{
	struct btf *types = btf__new_empty();
	int integer = btf__add_int(types, "int", 4, BTF_INT_SIGNED);
	int proto = btf__add_func_proto(types, integer);
	int entry = btf__add_func(types, "entry", BTF_FUNC_GLOBAL, proto);
	int writer = btf__add_func(types, "writer", BTF_FUNC_GLOBAL, proto);
	int other = btf__add_func(types, "other", BTF_FUNC_GLOBAL, proto);
	struct bpf_func_info info[] = {{0, entry}, {2, other}, {4, writer}};
	struct ebpfos_named_field_access rows[] = {{"writer", 112, 8, 8}, {"absent", 112, 0, 8}};
	struct bpf_ebpfos_field_access bound[2];
	__u32 count = 0;

#define BIND(writes, n, cap) ebpfos_bind_field_authority(types, info, 3, sizeof(info[0]), \
		writes, n, bound, cap, &count)
	puts("case,passed");
	assert(!BIND(rows, 2, 2) && count == 1 && bound[0].func_info_idx == 2);
	puts("final_function_order,1");
	assert(bound[0].offset == 8 && bound[0].size == 8);
	puts("exact_field_span,1");
	info[1].type_id = writer;
	assert(!BIND(rows, 2, 2) && count == 1 && bound[0].func_info_idx == 2);
	puts("repeated_writer_uses_final_order,1");
	info[1].type_id = other;
	/* The actual caller-owned array still has two elements. */
	assert(!BIND(rows, 1, 0) && count == 1);
	puts("nominal_capacity_does_not_gate,1");
	info[1].type_id = integer;
	assert(!BIND(rows, 1, 2) && count == 1 && bound[0].func_info_idx == 2);
	puts("other_btf_records_do_not_refuse,1");
	info[1].type_id = other;
	rows[0].size = 9;
	assert(!BIND(rows, 1, 2) && count == 1 && bound[0].size == 9);
	puts("span_is_forwarded,1");
	rows[0].size = 8;
	assert(!BIND(rows + 1, 1, 2) && count == 0);
	puts("absent_function_grants_nothing,1");
	struct { struct bpf_func_info info; __u32 extension; } extended[] = {
		{{0, entry}, 0}, {{2, other}, 0}, {{4, writer}, 0}};
	assert(!ebpfos_bind_field_authority(types, extended, 3, sizeof(extended[0]),
		rows, 1, bound, 2, &count) && count == 1 && bound[0].func_info_idx == 2);
	puts("extended_func_info_stride,1");
	int encoded = btf__add_func(types, "__wk_btf_777269746572", BTF_FUNC_GLOBAL, proto);
	info[2].type_id = encoded;
	assert(!BIND(rows, 1, 2) && count == 1 && bound[0].func_info_idx == 2);
	puts("encoded_final_writer,1");
	info[1].type_id = writer;
	assert(!BIND(rows, 1, 2) && count == 1 && bound[0].func_info_idx == 2);
	puts("encoded_and_literal_use_final_order,1");
	info[1].type_id = other;
	rows[0].function = "other";
	assert(!BIND(rows, 1, 2) && count == 1 && bound[0].func_info_idx == 1);
	puts("encoded_writer_gets_no_other_authority,1");
	rows[0].function = "writer";
	info[2].type_id = btf__add_func(types, "__wk_btf_7772697465720", BTF_FUNC_GLOBAL, proto);
	assert(!BIND(rows, 1, 2) && count == 0);
	puts("partial_encoding_grants_nothing,1");
	int array = btf__add_array(types, integer, integer, 3);
	int storage = btf__add_struct(types, "storage", 16);
	assert(!btf__add_field(types, "slots", array, 32, 0));
	int root = btf__add_struct(types, "context", 24);
	assert(!btf__add_field(types, "counter", integer, 0, 0));
	assert(!btf__add_field(types, "flags", integer, 32, 3));
	assert(!btf__add_field(types, "private", storage, 64, 0));
#define SLICE(path, at, size) ebpfos_array_write_request(types, root, path, "entry", at, size, rows)
	assert(!SLICE("private.slots", 10, 2));
	assert(!BIND(rows, 1, 2) && count == 1 && bound[0].func_info_idx == 0);
	assert(bound[0].btf_id == (unsigned)root && bound[0].offset == 22 && bound[0].size == 2);
	assert(SLICE("private.slots", 3, 2) == -EINVAL);
	assert(SLICE("private.slots", 12, 1) == -EINVAL);
	assert(SLICE("private.slots", ~0u, 4) == -EINVAL);
	assert(SLICE("private", 0, 4) == -EINVAL);
	assert(SLICE("private.slot", 0, 4) == -ENOENT);
	puts("nested_array_slice,1");
	struct bpf_insn code[] = {
		{ BPF_LDX | BPF_MEM | BPF_DW, 6, 1, 0, 0 },
		{ BPF_ST | BPF_MEM | BPF_W, 6, 0, 12, 0 },
		{ BPF_STX | BPF_MEM | BPF_W, 6, 2, 12, 0 },
		{ BPF_ST | BPF_MEM | BPF_H, 6, 0, 22, 0 },
		{ BPF_ST | BPF_MEM | BPF_B, 7, 0, 19, 0 },
		{ BPF_ST | BPF_MEM | BPF_B, 6, 0, 24, 0 },
		{ BPF_JMP | BPF_EXIT, 0, 0, 0, 0 },
	};
#define COLLECT(cap) ebpfos_callback_writes(types, root, "private.slots", "entry", \
		code, sizeof(code) / sizeof(code[0]), rows, cap, &count)
	assert(!COLLECT(2) && count == 2);
	assert(rows[0].offset == 12 && rows[0].size == 4);
	assert(rows[1].offset == 22 && rows[1].size == 2);
	assert(COLLECT(1) == -ENOSPC && !count);
	code[1].off = 0;
	code[2].off = 4; /* bitfield */
	code[3].off = 0; /* partial scalar */
	assert(!COLLECT(2) && count == 1 && rows[0].offset == 0 && rows[0].size == 4);
	code[2].off = 12;
	assert(!COLLECT(2) && count == 2 && rows[1].offset == 12);
	assert(!ebpfos_callback_writes(types, root, NULL, "entry", code,
		sizeof(code) / sizeof(code[0]), rows, 2, &count) && count == 1);
	code[2] = (struct bpf_insn){ BPF_ALU64 | BPF_ADD | BPF_K, 6, 0, 0, 4 };
	assert(COLLECT(2) == -EOPNOTSUPP && !count);
	int kop = btf__add_func(types, "bpf_ebpfos_kop_example", BTF_FUNC_GLOBAL, proto);
	code[0].dst_reg = code[3].dst_reg = 4;
	code[1] = (struct bpf_insn){ BPF_ALU64 | BPF_MOV, 0, BPF_PSEUDO_KOP_SIDECAR, 0, 0 };
	code[2] = (struct bpf_insn){ BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_KOP_CALL, 0, kop };
	code[3].off = 22;
	assert(COLLECT(2) == -EOPNOTSUPP && !count);
	assert(btf__add_decl_tag(types, "bpf_kop_preserved_regs:16", kop, -1) > 0);
	assert(!COLLECT(2) && count == 1 && rows[0].offset == 22);
	assert(btf__add_decl_tag(types, "bpf_kop_preserved_regs:2", kop, -1) > 0);
	assert(COLLECT(2) == -EOPNOTSUPP && !count);
	puts("callback_field_stores,1");
	int add = btf__add_func(types, "bpf_ebpfos_kop_percpu_area_add32", BTF_FUNC_GLOBAL, proto);
	code[2].imm = add;
	code[1].dst_reg = 12;
	code[1].imm = 2 << 4;
#define AREA ebpfos_percpu_array_writes(types, root, "private.slots", "entry", code, 3, rows, 2, &count)
	assert(!AREA && count == 1 && rows[0].offset == 12 && rows[0].size == 4);
	code[3] = code[1];
	code[4] = code[2];
	assert(!ebpfos_percpu_array_writes(types, root, "private.slots", "entry",
		code, 5, rows, 1, &count) && count == 1);
	code[3].dst_reg = 0;
	code[3].off = 1;
	assert(ebpfos_percpu_array_writes(types, root, "private.slots", "entry",
		code, 5, rows, 1, &count) == -ENOSPC && !count);
	code[1].dst_reg = 14;
	assert(AREA == -EINVAL && !count);
	code[1].dst_reg = 12;
	code[1].imm = 3 << 4;
	assert(AREA == -EINVAL && !count);
	code[1].imm = 0;
	code[1].src_reg = 0;
	assert(AREA == -EINVAL && !count);
	code[2].imm = kop;
	assert(!AREA && !count);
	btf__free(types);
	return 0;
}
