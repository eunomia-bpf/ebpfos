// SPDX-License-Identifier: GPL-2.0-only
// Only execute the bounded TCP pair under explicit safe field grants.
#include "../../tools/componentizer/idioms/field_authority.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <err.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <unistd.h>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <cstring>

static bpf_object *object;
static bpf_ebpfos_field_access fields[2];
static unsigned record_id, first_offset, second_offset;
static const char *owner;
enum field_request { NEITHER = 0, FIRST = 1, SECOND = 2, BOTH = FIRST | SECOND };
static field_request requests;
static bool safe;
static char verifier_log[1 << 20];

static int prepare(bpf_program *, bpf_prog_load_opts *opts, long)
{
	ebpfos_named_field_access named[2];
	unsigned n = 0;
	if (requests & FIRST)
		named[n++] = {owner, record_id, first_offset, 4};
	if (requests & SECOND)
		named[n++] = {owner, record_id, second_offset, 4};
	__u32 count = 0;
	int error = 0;

	if (n)
		error = ebpfos_bind_field_authority(bpf_object__btf(object),
			opts->func_info, opts->func_info_cnt, opts->func_info_rec_size,
			named, n, fields, 2, &count);
	if (error)
		return error;
	opts->ebpfos_field_accesses = count ? fields : nullptr;
	opts->ebpfos_field_access_cnt = count;
	return 0;
}

static int checked(int rc)
{
	if (rc < 0)
		err(2, "TCP field test");
	return rc;
}

static bpf_prog_info profile(bpf_program *program)
{
	bpf_prog_info info{};
	__u32 size = sizeof(info);
	auto policy = safe ? BPF_POLICY_SAFE : BPF_POLICY_LIVEPATCH;

	checked(bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size));
	if (size < offsetof(bpf_prog_info, safety_policy) + sizeof(info.safety_policy) ||
	    info.safety_policy != policy || info.tier != BPF_PROG_TIER_VERIFIED ||
	    !info.verified_insns)
		errx(3, "unexpected profile for %s", bpf_program__name(program));
	return info;
}

static tcp_info sample(int fd)
{
	tcp_info value{};
	socklen_t len = sizeof(value);
	checked(getsockopt(fd, IPPROTO_TCP, TCP_INFO, &value, &len));
	return value;
}

static void exercise(bpf_program *program)
{
	constexpr char algorithm[] = "field_test";
	alarm(20);
	int stats = checked(bpf_enable_stats(BPF_STATS_RUN_TIME));
	auto *table = bpf_object__find_map_by_name(object, "field_ops");
	auto *link = table ? bpf_map__attach_struct_ops(table) : nullptr;
	if (!link)
		err(2, "attach field_ops");
	auto *out = std::fopen("/output/connections.csv", "w");
	if (!out)
		err(2, "connections");
	std::fputs("trial,batch,id,before,after,runs,retrans\n", out);
	for (int trial = 0; trial < 3; ++trial) {
		sockaddr_in addr{};
		addr.sin_family = AF_INET;
		addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
		socklen_t len = sizeof(addr);
		int listener = checked(socket(AF_INET, SOCK_STREAM, 0));
		int sender = checked(socket(AF_INET, SOCK_STREAM, 0));
		checked(bind(listener, reinterpret_cast<sockaddr *>(&addr), len));
		checked(getsockname(listener, reinterpret_cast<sockaddr *>(&addr), &len));
		checked(listen(listener, 1));
		checked(setsockopt(sender, IPPROTO_TCP, TCP_CONGESTION, algorithm, sizeof(algorithm) - 1));
		int mss = 1024;
		checked(setsockopt(sender, IPPROTO_TCP, TCP_MAXSEG, &mss, sizeof(mss)));
		checked(connect(sender, reinterpret_cast<sockaddr *>(&addr), len));
		int peer = checked(accept(listener, nullptr, nullptr));
		for (int batch = 0; batch < 2; ++batch) {
			auto start = profile(program);
			auto before = sample(sender);
			char sent[32768] = "fields", received[sizeof(sent)];
			if (send(sender, sent, sizeof(sent), 0) != sizeof(sent) ||
			    recv(peer, received, sizeof(received), MSG_WAITALL) != sizeof(sent) ||
			    std::memcmp(sent, received, sizeof(sent)))
				errx(2, "loopback payload mismatch");
			while (sample(sender).tcpi_unacked)
				usleep(1000);
			auto after = sample(sender);
			auto end = profile(program);
			if (end.id != start.id || end.run_cnt <= start.run_cnt)
				errx(3, "no calls to the selected TCP program");
			std::fprintf(out, "%d,%d,%u,%u,%u,%llu,%u\n", trial, batch, end.id,
				     before.tcpi_snd_cwnd, after.tcpi_snd_cwnd,
				     end.run_cnt - start.run_cnt, after.tcpi_total_retrans);
			std::fflush(out);
		}
		close(peer);
		close(sender);
		close(listener);
	}
	std::fclose(out);
	checked(bpf_link__destroy(link));
	int probe = checked(socket(AF_INET, SOCK_STREAM, 0));
	if (!setsockopt(probe, IPPROTO_TCP, TCP_CONGESTION, algorithm, sizeof(algorithm) - 1) || errno != ENOENT)
		errx(3, "field_test still registered");
	close(probe);
	close(stats);
	alarm(0);
}

static void load(const char *name, unsigned test, const char *function,
		 field_request request, bool execute = false)
{
	char file[80];
	std::snprintf(file, sizeof(file), "/case-%u.o", test);
	owner = function;
	requests = request;
	std::memset(verifier_log, 0, sizeof(verifier_log));
	object = bpf_object__open_file(file, nullptr);
	if (libbpf_get_error(object))
		std::exit(2);
	auto *program = bpf_object__find_program_by_name(object, "entry");
	if (!program || bpf_program__set_prepare_load_fn(program, prepare, 0))
		std::exit(2);
	bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
	bpf_program__set_log_level(program, 2);
	bpf_program *member;
	bpf_object__for_each_program(member, object) {
		checked(bpf_program__set_flags(member, bpf_program__flags(member) | BPF_F_EBPFOS_COMPONENT));
		if (safe)
			checked(bpf_program__set_safety_policy(member, BPF_POLICY_SAFE));
	}
	int error = bpf_object__load(object);
	if (!error) {
		bpf_object__for_each_program(member, object)
			if (profile(member).run_cnt)
				std::exit(3);
		if (execute)
			exercise(program);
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
	bool run_pair = argc == 3 && !std::strcmp(argv[1], "safe") && !std::strcmp(argv[2], "run");
	if (!run_pair && (argc != 2 || (std::strcmp(argv[1], "safe") && std::strcmp(argv[1], "livepatch"))))
		return 2;
	safe = !std::strcmp(argv[1], "safe");
	btf *types = btf__load_vmlinux_btf();
	if (libbpf_get_error(types))
		return 2;
	select_fields(types, "task_struct", "flags", "pid");
	std::puts("case,loaded,error");
	load("original_field", 0, "entry", FIRST);
	load("existing_second_field", 1, "entry", BOTH);
	load("new_scalar_field", 1, "entry", FIRST);
	load("typed_pointer", 2, "entry", FIRST);
	load("forged_pointer", 3, "entry", FIRST);
	load("partial_pointer", 4, "entry", FIRST);
	load("missing_authority", 1, "entry", NEITHER);
	load("wrong_function", 5, "entry", BOTH);
	load("callee_other_field", 5, "writer", FIRST);
	load("callee_authority", 5, "writer", BOTH);

	select_fields(types, "tcp_sock", "snd_cwnd", "snd_cwnd_cnt");
	load("window", 6, "entry", FIRST);
	load("counter", 7, "entry", SECOND);
	load("both", 8, "entry", BOTH, run_pair);
	load("window_unrequested", 6, "entry", NEITHER);
	load("counter_unrequested", 7, "entry", FIRST);
	load("both_partial", 8, "entry", FIRST);
	btf__free(types);
	return 0;
}
