// SPDX-License-Identifier: GPL-2.0-only
/* Load-only probe for a declared BTF scalar write in component hooks. */
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static char log_buf[1 << 20];

static int task_flags(const struct btf *btf, unsigned *type_id,
		      unsigned *offset, unsigned *size)
{
	int id = btf__find_by_name_kind(btf, "task_struct", BTF_KIND_STRUCT);
	const struct btf_type *type;
	if (id < 0) return -1;
	type = btf__type_by_id(btf, id);
	for (unsigned i = 0; i < btf_vlen(type); ++i) {
		const struct btf_member *member = &btf_members(type)[i];
		if (strcmp(btf__name_by_offset(btf, member->name_off), "flags") ||
		    btf_member_bitfield_size(type, i)) continue;
		const struct btf_type *value = btf__type_by_id(btf, member->type);
		if (!value || !btf_is_int(value) ||
		    btf__resolve_size(btf, member->type) != 4 ||
		    btf_member_bit_offset(type, i) % 8) return -1;
		*type_id = id;
		*offset = btf_member_bit_offset(type, i) / 8;
		*size = 4;
		return *offset <= 32767 ? 0 : -1;
	}
	return -1;
}

static int attempt(unsigned offset, const struct bpf_ebpfos_field_access *fields,
		   unsigned count, int grant, enum bpf_prog_type type,
		   unsigned attach_btf_id)
{
	struct bpf_insn insns[] = {
		{ .code = BPF_JMP | BPF_CALL, .imm = BPF_FUNC_get_current_task_btf },
		{ .code = BPF_ALU64 | BPF_MOV | BPF_X, .dst_reg = 1, .src_reg = 0 },
		{ .code = BPF_LDX | BPF_MEM | BPF_W, .dst_reg = 2, .src_reg = 1,
		  .off = offset },
		{ .code = BPF_STX | BPF_MEM | BPF_W, .dst_reg = 1, .src_reg = 2,
		  .off = offset },
		{ .code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = 0, .imm = 0 },
		{ .code = BPF_JMP | BPF_EXIT },
	};
	struct bpf_prog_load_opts opts = {
		.sz = sizeof(opts),
		.prog_flags = BPF_F_EBPFOS_COMPONENT,
		.expected_attach_type = type == BPF_PROG_TYPE_TRACING ?
			BPF_TRACE_FENTRY : 0,
		.attach_btf_id = attach_btf_id,
		.log_buf = log_buf,
		.log_size = sizeof(log_buf),
		.log_level = 2,
		.ebpfos_field_accesses = grant ? fields : NULL,
		.ebpfos_field_access_cnt = grant ? count : 0,
	};
	int fd;
	memset(log_buf, 0, sizeof(log_buf));
	fd = bpf_prog_load(type, "u_field_load", "GPL",
			   insns, sizeof(insns) / sizeof(insns[0]), &opts);
	printf("%s fd=%d\n", grant ? "GRANT" : "CONTROL", fd);
	if (fd < 0)
		printf("%s_LOG %s\n", grant ? "GRANT" : "CONTROL", log_buf);
	else
		close(fd);
	return fd >= 0;
}

static int read_declarations(const char *path,
			     struct bpf_ebpfos_field_access *fields,
			     unsigned capacity, unsigned *count)
{
	FILE *input = fopen(path, "r");
	struct bpf_ebpfos_field_access field = {};
	char line[128];
	char extra;
	if (!input) return -1;
	while (fgets(line, sizeof(line), input)) {
		if (*count == capacity ||
		    sscanf(line, "%u %u %u %c", &field.btf_id, &field.offset,
			   &field.size, &extra) != 3 ||
		    !field.btf_id || !field.size) {
			fclose(input);
			return -1;
		}
		fields[(*count)++] = field;
	}
	int done = feof(input) && *count && !ferror(input);
	if (fclose(input) || !done) return -1;
	return 0;
}

int main(int argc, char **argv)
{
	int tracing = argc > 1 && !strcmp(argv[1], "--tracing");
	const char *declaration = tracing ? (argc == 3 ? argv[2] : NULL) :
		(argc == 2 ? argv[1] : NULL);
	enum bpf_prog_type type = tracing ? BPF_PROG_TYPE_TRACING :
		BPF_PROG_TYPE_RAW_TRACEPOINT;
	struct btf *btf = btf__parse("/sys/kernel/btf/vmlinux", NULL);
	struct bpf_ebpfos_field_access fields[16] = {};
	struct bpf_ebpfos_field_access expected = {};
	int attach_btf_id = 0;
	unsigned count = 0;
	if (argc > (tracing ? 3 : 2)) return 2;
	if (libbpf_get_error(btf) ||
	    task_flags(btf, &expected.btf_id, &expected.offset, &expected.size)) {
		puts("BTF_FIELD_MISSING");
		return 1;
	}
	if (tracing) {
		attach_btf_id = btf__find_by_name_kind(btf, "__x64_sys_read",
							 BTF_KIND_FUNC);
		if (attach_btf_id < 0) {
			puts("BTF_ATTACH_MISSING");
			btf__free(btf);
			return 1;
		}
	}
	if (declaration) {
		if (read_declarations(declaration, fields, 16, &count)) {
			puts("DECLARATION_MISMATCH");
			btf__free(btf);
			return 1;
		}
		int found = 0;
		for (unsigned i = 0; i < count; ++i)
			found |= fields[i].btf_id == expected.btf_id &&
				 fields[i].offset == expected.offset &&
				 fields[i].size == expected.size;
		if (!found) {
			puts("DECLARATION_MISMATCH");
			btf__free(btf);
			return 1;
		}
	} else {
		fields[count++] = expected;
	}
	printf("FIELD %u %u %u DECLARATIONS %u\n", expected.btf_id,
	       expected.offset, expected.size, count);
	int control = attempt(expected.offset, fields, count, 0, type, attach_btf_id);
	int grant = attempt(expected.offset, fields, count, 1, type, attach_btf_id);
	btf__free(btf);
	return !control && grant ? 0 : 1;
}
