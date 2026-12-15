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
static unsigned task_type, flags_offset, pid_offset;
static const char *owner;
static unsigned requests;
static bool safe;
static char verifier_log[1 << 20];

static int prepare(bpf_program *, bpf_prog_load_opts *opts, long)
{
	ebpfos_named_field_access named[] = {
		{owner, task_type, flags_offset, 4},
		{owner, task_type, pid_offset, 4},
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
		    info.safety_policy != policy || info.tier != BPF_PROG_TIER_VERIFIED)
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

int main(int argc, char **argv)
{
	if (argc != 2 || (std::strcmp(argv[1], "safe") && std::strcmp(argv[1], "livepatch")))
		return 2;
	safe = !std::strcmp(argv[1], "safe");
	btf *types = btf__load_vmlinux_btf();
	if (libbpf_get_error(types))
		return 2;
	int id = btf__find_by_name_kind(types, "task_struct", BTF_KIND_STRUCT);
	if (id <= 0)
		return 2;
	task_type = id;
	const btf_type *record = btf__type_by_id(types, id);
	bool found = false, found_pid = false;
	for (unsigned i = 0; i < btf_vlen(record); ++i)
		if (!std::strcmp(btf__name_by_offset(types, btf_members(record)[i].name_off), "flags")) {
			flags_offset = btf_member_bit_offset(record, i) / 8;
			found = true;
		}
		else if (!std::strcmp(btf__name_by_offset(types, btf_members(record)[i].name_off), "pid")) {
			pid_offset = btf_member_bit_offset(record, i) / 8;
			found_pid = true;
		}
	btf__free(types);
	if (!found || !found_pid)
		return 2;
	libbpf_prog_handler_opts handler{};
	handler.sz = sizeof(handler);
	handler.prog_prepare_load_fn = prepare;
	int registered = libbpf_register_prog_handler("raw_tp+",
		BPF_PROG_TYPE_RAW_TRACEPOINT, (bpf_attach_type)0, &handler);
	if (registered < 0)
		return 2;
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
	libbpf_unregister_prog_handler(registered);
	return 0;
}
