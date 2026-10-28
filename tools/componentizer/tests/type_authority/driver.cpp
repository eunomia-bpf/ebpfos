// SPDX-License-Identifier: GPL-2.0-only
// Load-only comparison of exact-field and source-type authority. No program
// in this diagnostic is attached, test-run or published.
#include "../../effects/type_authority.h"
#include "../../idioms/field_authority.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

using Authority = ebpfos::effects::TypeWriteAuthority;
static bpf_object *object;
static std::vector<ebpfos_named_field_access> named;
static std::vector<bpf_ebpfos_field_access> bound;
static char log_buffer[1 << 20];

static int prepare(bpf_program *, bpf_prog_load_opts *opts, long)
{
	__u32 count = 0;
	bound.resize(named.size());
	int error = ebpfos_bind_field_authority(bpf_object__btf(object),
		opts->func_info, opts->func_info_cnt, opts->func_info_rec_size,
		named.data(), named.size(), bound.data(), bound.size(), &count);
	if (error) return error;
	opts->prog_flags |= BPF_F_EBPFOS_COMPONENT;
	opts->ebpfos_field_accesses = count ? bound.data() : nullptr;
	opts->ebpfos_field_access_cnt = count;
	return 0;
}

static unsigned field(const btf *types, unsigned root, const char *name)
{
	auto *record = btf__type_by_id(types, root);
	for (unsigned i = 0; i < btf_vlen(record); ++i)
		if (!std::strcmp(btf__name_by_offset(types, btf_members(record)[i].name_off), name))
			return btf_member_bit_offset(record, i) / 8;
	std::fprintf(stderr, "missing field %s\n", name);
	std::exit(2);
}

static void load(const char *label, const char *file,
	const Authority &authority, const Authority::Write &request, bool expected)
{
	auto fields = authority.supplement({request});
	named.clear();
	for (const auto &[function, type, offset, size] : fields)
		named.push_back({function.c_str(), type, offset, size});
	std::memset(log_buffer, 0, sizeof(log_buffer));
	object = bpf_object__open_file(file, nullptr);
	if (libbpf_get_error(object)) std::exit(2);
	auto *program = bpf_object__next_program(object, nullptr);
	bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer));
	bpf_program__set_log_level(program, 2);
	int error = bpf_object__load(object), saved = error ? errno : 0;
	std::printf("BEGIN_LOG %s\n%s\nEND_LOG %s\n", label, log_buffer, label);
	std::printf("LOAD case=%s admitted=%d expected=%d errno=%d uses_F=%d\n",
		label, !error, expected, saved, authority.usesF(request));
	std::fflush(stdout);
	bpf_object__close(object);
	if ((!error) != expected) std::exit(3);
}

int main()
{
	setvbuf(stdout, nullptr, _IONBF, 0);
	btf *types = btf__load_vmlinux_btf();
	if (libbpf_get_error(types)) return 2;
	int root = btf__find_by_name_kind(types, "task_struct", BTF_KIND_STRUCT);
	if (root <= 0) return 2;
	unsigned flags = field(types, root, "flags"), pid = field(types, root, "pid");
	unsigned parent = field(types, root, "real_parent"), type = root;
	Authority::Write original{"entry", type, flags, 4};
	Authority exact({original}, {});
	// The original source fixture writes flags of task_struct. The F policy
	// is the same header used by the whole-image source-inventory tool.
	Authority expanded({original}, {{"entry", {type}}});
	Authority other_function({original}, {{"other", {type}}});
	Authority other_type({original}, {{"entry", {type + 1}}});
	libbpf_prog_handler_opts handler = {};
	handler.sz = sizeof(handler); handler.prog_prepare_load_fn = prepare;
	int registered = libbpf_register_prog_handler("raw_tp+",
		BPF_PROG_TYPE_RAW_TRACEPOINT, (bpf_attach_type)0, &handler);
	if (registered < 0) return 2;
	std::printf("IDENTITY type=%u flags=%u pid=%u parent=%u\n", type, flags, pid, parent);
	load("original", "/bin/original.o", exact, original, true);
	load("default_type_authority", "/bin/scalar.o", exact, {"entry", type, pid, 4}, true);
	load("new_field_F", "/bin/scalar.o", expanded, {"entry", type, pid, 4}, true);
	load("pointer_F", "/bin/pointer.o", expanded, {"entry", type, parent, 8}, true);
	load("forged_pointer_F", "/bin/forged.o", expanded, {"entry", type, parent, 8}, false);
	load("partial_pointer_F", "/bin/partial.o", expanded, {"entry", type, parent, 4}, false);
	// Optional compiler projection hints cannot subtract the original entry's
	// type certificate. Real callee-owner separation is tested by the default
	// verifier regression in runtime/tests/test_type_authority_kvm.py.
	load("original_type_without_function_hint", "/bin/scalar.o", other_function, {"entry", type, pid, 4}, true);
	load("original_type_without_type_hint", "/bin/scalar.o", other_type, {"entry", type, pid, 4}, true);
	libbpf_unregister_prog_handler(registered);
	btf__free(types);
	std::puts("TYPE_AUTHORITY_CONTROL_PASS executed_programs=0");
	return 0;
}
