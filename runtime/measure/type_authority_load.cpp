// SPDX-License-Identifier: GPL-2.0-only
// Load the same field requests under both policies without running a writer.
#include "../../tools/componentizer/idioms/field_authority.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <cstring>

static bpf_object *object;
static bpf_ebpfos_field_access fields[2];
static unsigned record_id, first_offset, second_offset;
static const char *owner;
static unsigned requests;
static bool safe;
static char verifier_log[1 << 20];

static int prepare(bpf_program *, bpf_prog_load_opts *opts, long)
{
	ebpfos_named_field_access named[] = {
		{owner, record_id, first_offset, 4},
		{owner, record_id, second_offset, 4},
	};
	__u32 count = 0;
	int error = 0;

	if (requests)
		error = ebpfos_bind_field_authority(bpf_object__btf(object),
			opts->func_info, opts->func_info_cnt, opts->func_info_rec_size,
			named, requests, fields, 2, &count);
	if (error)
		return error;
	opts->prog_flags |= BPF_F_EBPFOS_COMPONENT;
	opts->ebpfos_field_accesses = count ? fields : nullptr;
	opts->ebpfos_field_access_cnt = count;
	return 0;
}

static void load(const char *name, unsigned test, const char *function,
		 unsigned request_count)
{
	char file[80];
	std::snprintf(file, sizeof(file), "/case-%u.o", test);
	owner = function;
	requests = request_count;
	std::memset(verifier_log, 0, sizeof(verifier_log));
	object = bpf_object__open_file(file, nullptr);
	if (libbpf_get_error(object))
		std::exit(2);
	auto *program = bpf_object__next_program(object, nullptr);
	if (!program || bpf_program__set_prepare_load_fn(program, prepare, 0))
		std::exit(2);
	bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
	bpf_program__set_log_level(program, 2);
	if (safe && bpf_program__set_safety_policy(program, BPF_POLICY_SAFE))
		std::exit(2);
	int error = bpf_object__load(object);
	if (!error) {
		bpf_prog_info info{};
		__u32 size = sizeof(info);
		auto policy = safe ? BPF_POLICY_SAFE : BPF_POLICY_LIVEPATCH;
		if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size) ||
		    size < offsetof(bpf_prog_info, safety_policy) + sizeof(info.safety_policy) ||
		    info.safety_policy != policy || info.tier != BPF_PROG_TIER_VERIFIED ||
		    !info.verified_insns || info.run_cnt)
			std::exit(3);
	}
	std::printf("%s,%d,%d\n", name, !error, error);
	std::fflush(stdout);
	std::snprintf(file, sizeof(file), "/output/%s-%s.verifier",
		      safe ? "safe" : "livepatch", name);
	FILE *log = std::fopen(file, "w");
	if (!log)
		std::exit(2);
	std::fputs(verifier_log, log);
	std::fclose(log);
	bpf_object__close(object);
}

static unsigned offset(const btf *types, const btf_type *record, const char *name)
{
	for (unsigned i = 0; i < btf_vlen(record); ++i) {
		const auto &member = btf_members(record)[i];
		if (std::strcmp(name, btf__name_by_offset(types, member.name_off)))
			continue;
		unsigned bits = btf_member_bit_offset(record, i);
		if (bits % 8 || btf_member_bitfield_size(record, i) ||
		    btf__resolve_size(types, member.type) != 4)
			std::exit(2);
		return bits / 8;
	}
	std::exit(2);
}

static void select_fields(const btf *types, const char *name, const char *first,
			  const char *second)
{
	int id = btf__find_by_name_kind(types, name, BTF_KIND_STRUCT);
	if (id <= 0)
		std::exit(2);
	record_id = id;
	const btf_type *record = btf__type_by_id(types, id);
	first_offset = offset(types, record, first);
	second_offset = offset(types, record, second);
}

int main(int argc, char **argv)
{
	if (argc != 2 || (std::strcmp(argv[1], "safe") && std::strcmp(argv[1], "livepatch")))
		return 2;
	safe = !std::strcmp(argv[1], "safe");
	btf *types = btf__load_vmlinux_btf();
	if (libbpf_get_error(types))
		return 2;
	select_fields(types, "task_struct", "flags", "pid");
	std::puts("case,loaded,error");
	// One request covers flags. Two cover flags and pid for the named function.
	load("original_field", 0, "entry", 1);
	load("existing_second_field", 1, "entry", 2);
	load("new_scalar_field", 1, "entry", 1);
	load("typed_pointer", 2, "entry", 1);
	load("forged_pointer", 3, "entry", 1);
	load("partial_pointer", 4, "entry", 1);
	load("missing_authority", 1, "entry", 0);
	load("wrong_function", 5, "entry", 2);
	load("callee_other_field", 5, "writer", 1);
	load("callee_authority", 5, "writer", 2);

	select_fields(types, "tcp_sock", "snd_cwnd", "snd_cwnd_cnt");
	load("window", 6, "entry", 1);
	load("counter", 7, "entry", 2);
	load("both", 8, "entry", 2);
	load("window_unrequested", 6, "entry", 0);
	load("counter_unrequested", 7, "entry", 1);
	load("both_partial", 8, "entry", 1);
	btf__free(types);
	return 0;
}
