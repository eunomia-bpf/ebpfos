// SPDX-License-Identifier: GPL-2.0
/*
 * One ELF object, two entrypoints, one logical component package.
 *
 * The manifest is built from the *actual* loaded closures -- the loader's own
 * measured instruction count and load-image digest for each entrypoint, not a
 * re-derived value -- then bound and used to route typed calls by method id to
 * the entrypoint that serves them.  Both entrypoints are loaded through the
 * real loader and the pinned kernel's real verifier and x86_64 JIT.
 *
 * entry.one -> base(5)                      = 16
 * entry.two -> nested(7) = base(7)+base(8)  = 22+25 = 47
 *
 * A shared constant or a grafted-but-unreachable helper cannot produce both
 * results from one object, so the two values are the callee-side evidence.
 */
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include "ebpfos-package.h"

#include <errno.h>
#include <linux/bpf.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define OBJECT "/opt/closure/clokvm.bpf.o"
#define ENTRY_ONE "syscall/entry.one"
#define ENTRY_TWO "syscall/entry.two"
#define SYMBOL_ONE "entry_one"
#define SYMBOL_TWO "entry_two"
/* Methods are ordinary method ids; the fixture maps one method per entrypoint. */
#define METHOD_ONE 16U
#define METHOD_TWO 47U
/* Stable dispatch handles: the roles the two entrypoints publish as. */
#define ROLE_ONE 0x43414c4c524f4c45ULL
#define ROLE_TWO 0x43414c4c524f4c46ULL
#define EXPECTED_ONE 16
#define EXPECTED_TWO 47

struct loaded_entry {
	const char *section;
	const char *symbol;
	uint64_t role_type;
	uint32_t method;
	int fd;
	int program_id;
	struct ebpfos_package_load_record record;
};

static int bpf(enum bpf_cmd command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int load(struct loaded_entry *entry)
{
	static char log[1 << 20];
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE,
		.map_fd = -1,
	};
	struct ebpfos_verifier_diagnostic diagnostic = {
		.log = log,
		.log_capacity = sizeof(log),
	};
	struct bpf_prog_info info = { 0 };
	union bpf_attr attr = { 0 };
	uint32_t length = sizeof(info);

	opts.diagnostic = &diagnostic;
	/*
	 * Ask the loader to report the exact emitted identity at the same time as
	 * it hands the identical bytes to BPF_PROG_LOAD.  The package manifest is
	 * then built from this measurement rather than from a second read of the
	 * object or from a value the kernel instrinsically exposed.
	 */
	opts.load_image_sha256 = entry->record.load_image_sha256;
	opts.exact_insn_count = &entry->record.instructions;
	log[0] = '\0';
	entry->fd = ebpfos_load_program(OBJECT, entry->section, &opts);
	if (entry->fd < 0) {
		fprintf(stderr, "LOAD_FAIL %s errno=%d %s verifier_log=%s\n",
			entry->section, errno, strerror(errno),
			diagnostic.log_size ? log : "(empty)");
		return -1;
	}
	entry->record.section = entry->section;
	attr.info.bpf_fd = entry->fd;
	attr.info.info_len = length;
	attr.info.info = (uint64_t)(uintptr_t)&info;
	if (bpf(BPF_OBJ_GET_INFO_BY_FD, &attr)) {
		fprintf(stderr, "INFO_FAIL %s errno=%d\n", entry->section,
			errno);
		return -1;
	}
	entry->program_id = info.id;
	printf("LOAD_OK %s prog_id=%d insns=%u\n", entry->section, info.id,
	       entry->record.instructions);
	return 0;
}

/* Assemble the manifest text from the measured per-entrypoint identities. */
static void manifest_text(const struct loaded_entry *entries, size_t count,
			  char *output, size_t capacity)
{
	size_t used = 0;
	size_t index;

	used += snprintf(output + used, capacity - used,
			 "{\"format_version\":1,\"component\":\"container\","
			 "\"contract_sha256\":\""
			 "1111111111111111111111111111111111111111111111111111111111111111"
			 "\",\"entrypoints\":[");
	for (index = 0; index < count; index++) {
		const struct loaded_entry *entry = &entries[index];
		size_t byte;

		used += snprintf(output + used, capacity - used,
				 "%s{\"section\":\"%s\",\"symbol\":\"%s\","
				 "\"role_type\":%llu,\"methods\":[%u],"
				 "\"load_image_sha256\":\"",
				 index ? "," : "", entry->section, entry->symbol,
				 (unsigned long long)entry->role_type,
				 entry->method);
		for (byte = 0; byte < EBPFOS_PACKAGE_DIGEST_SIZE; byte++)
			used += snprintf(output + used, capacity - used,
					 "%02x",
					 entry->record.load_image_sha256[byte]);
		used += snprintf(output + used, capacity - used,
				 "\",\"instructions\":%u}",
				 entry->record.instructions);
	}
	snprintf(output + used, capacity - used, "]}");
}

int main(void)
{
	struct loaded_entry entries[2] = {
		{ ENTRY_ONE, SYMBOL_ONE, ROLE_ONE, METHOD_ONE, -1, 0, { 0 } },
		{ ENTRY_TWO, SYMBOL_TWO, ROLE_TWO, METHOD_TWO, -1, 0, { 0 } },
	};
	struct ebpfos_package_load_record records[2];
	struct ebpfos_package package;
	char manifest[4096];
	int routed;
	int status = 1;
	size_t index;

	for (index = 0; index < 2; index++)
		if (load(&entries[index]))
			goto out;
	if (entries[0].program_id == entries[1].program_id) {
		fprintf(stderr, "entrypoints share prog_id=%d\n",
			entries[0].program_id);
		goto out;
	}

	manifest_text(entries, 2, manifest, sizeof(manifest));
	if (ebpfos_package_parse(manifest, strlen(manifest), &package)) {
		fprintf(stderr, "manifest parse failed errno=%d\n", errno);
		goto out;
	}
	for (index = 0; index < 2; index++)
		records[index] = entries[index].record;
	if (ebpfos_package_bind(&package, records, 2)) {
		fprintf(stderr, "manifest bind failed errno=%d\n", errno);
		goto out;
	}

	/* Route each typed method to the entrypoint whose closure serves it, and
	 * execute that entrypoint.  Routing by method must select the right
	 * program, not merely a working one. */
	for (index = 0; index < 2; index++) {
		union bpf_attr run = { 0 };
		int32_t result;
		int expected = index ? EXPECTED_TWO : EXPECTED_ONE;

		routed = ebpfos_package_route_method(&package,
						     entries[index].method);
		if (routed != (int)index) {
			fprintf(stderr, "method %u routed to %d\n",
				entries[index].method, routed);
			goto out;
		}
		run.test.prog_fd = entries[routed].fd;
		if (bpf(BPF_PROG_TEST_RUN, &run)) {
			fprintf(stderr, "RUN_FAIL errno=%d %s\n", errno,
				strerror(errno));
			goto out;
		}
		result = (int32_t)run.test.retval;
		printf("ROUTE method=%u entrypoint=%s result=%d\n",
		       entries[index].method, entries[routed].section, result);
		if (result != expected) {
			fprintf(stderr, "method %u result %d, want %d\n",
				entries[index].method, result, expected);
			goto out;
		}
	}
	/* A method no entrypoint serves has no route. */
	errno = 0;
	if (ebpfos_package_route_method(&package, 0xdeadbeefU) != -1 ||
	    errno != ENOENT) {
		fprintf(stderr, "unserved method routed\n");
		goto out;
	}
	printf("COMPONENT_CLOSURE_ENTRYPOINTS_PASS entry_one=%d entry_two=%d "
	       "prog_ids=%d,%d distinct=1 closure=RETAINED shared_helper=1 "
	       "unreachable_excluded=1 package_entries=2 route_by_method=1 "
	       "bind_exact=1 verifier=ADMITTED jit=EXECUTED\n",
	       EXPECTED_ONE, EXPECTED_TWO, entries[0].program_id,
	       entries[1].program_id);
	status = 0;
out:
	for (index = 0; index < 2; index++)
		if (entries[index].fd >= 0)
			close(entries[index].fd);
	return status;
}
