// SPDX-License-Identifier: GPL-2.0-only
// Exercise type authority with the original exact-field certificate unchanged.
#include "../../tools/componentizer/idioms/field_authority.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>

static bpf_object *object;
static bpf_ebpfos_field_access fields[2];
static unsigned task_type, flags_offset, pid_offset;
static const char *owner;
static bool certificate;
static bool exact_field;
static char verifier_log[1 << 20];

static int prepare(bpf_program *, bpf_prog_load_opts *opts, long)
{
	ebpfos_named_field_access named[] = {
		{owner, task_type, flags_offset, 4},
		{owner, task_type, pid_offset, 4},
	};
	__u32 count = 0;
	int error = 0;

	if (certificate)
		error = ebpfos_bind_field_authority(bpf_object__btf(object),
			opts->func_info, opts->func_info_cnt, opts->func_info_rec_size,
			named, exact_field ? 2 : 1, fields, 2, &count);
	if (error)
		return error;
	opts->prog_flags |= BPF_F_EBPFOS_COMPONENT;
	opts->ebpfos_field_accesses = count ? fields : nullptr;
	opts->ebpfos_field_access_cnt = count;
	return 0;
}

static void load(const char *name, unsigned test, const char *function,
		 bool has_certificate, bool expected, const char *scope)
{
	char file[40];
	std::snprintf(file, sizeof(file), "/case-%u.o", test);
	owner = function;
	certificate = has_certificate;
	std::memset(verifier_log, 0, sizeof(verifier_log));
	object = bpf_object__open_file(file, nullptr);
	if (libbpf_get_error(object))
		std::exit(2);
	auto *program = bpf_object__next_program(object, nullptr);
	bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
	bpf_program__set_log_level(program, 2);
	int error = bpf_object__load(object);
	std::printf("%s,%d,%d,%d\n", name, !error, expected, error);
	std::fflush(stdout);
	std::snprintf(file, sizeof(file), "/output/%s.verifier", name);
	FILE *log = std::fopen(file, "w");
	if (!log)
		std::exit(2);
	std::fputs(verifier_log, log);
	std::fclose(log);
	bpf_object__close(object);
	if ((!error) != expected ||
	    (scope && (*scope ? !std::strstr(verifier_log, scope) :
			       std::strstr(verifier_log, "relies on verifier option F") != nullptr)))
		std::exit(3);
}

int main()
{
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
	std::puts("case,loaded,expected,error");
	load("original_field", 0, "entry", true, true, "");
	exact_field = true;
	load("existing_second_field", 1, "entry", true, true, "");
	exact_field = false;
	load("new_scalar_field", 1, "entry", true, true, "func#0 relies on verifier option F");
	load("typed_pointer", 2, "entry", true, true, "func#0 relies on verifier option F");
	load("forged_pointer", 3, "entry", true, false, nullptr);
	load("partial_pointer", 4, "entry", true, false, nullptr);
	load("missing_authority", 1, "entry", false, false, nullptr);
	load("wrong_function", 5, "entry", true, false, nullptr);
	load("callee_authority", 5, "writer", true, true, "func#1 relies on verifier option F");
	libbpf_unregister_prog_handler(registered);
	return 0;
}
