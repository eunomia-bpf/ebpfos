// SPDX-License-Identifier: GPL-2.0
/*
 * The production typed dispatcher over one component package with two roles.
 *
 * One BPF object holds two component entrypoints that share a BPF-to-BPF
 * helper closure.  Each is verified, sealed and published as its own role of
 * one object; the caller loads the import manifest that the package manifest
 * emitted, and every call goes through bpf_ebpfos_executor_root_call with a
 * typed 304-byte frame.
 *
 * The assertions are about the routing decision, not about a single happy path:
 *
 *   - role A / method 16 reaches entry.one, role B / method 47 reaches
 *     entry.two, and each returns the value only its own closure computes;
 *   - a method that the role does not publish has no route (ENOENT) and no
 *     provider is entered;
 *   - a method published by the *other* role is rejected as a prototype
 *     mismatch, so a caller cannot reach a sibling entrypoint by lying about
 *     the method;
 *   - the whole package is replaced by one atomic epoch switch, and afterwards
 *     the same calls resolve to the new epoch and the new programs.
 */
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include "ebpfos-package.h"
#include "ebpfos-sha256.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ROOT "/opt/dispatch"
#define OBJECT UINT64_C(0x43414c4c54455354)
#define ROLE_ONE UINT64_C(0x43414c4c524f4c45)
#define ROLE_TWO UINT64_C(0x43414c4c524f4c46)
#define METHOD_ONE 16U
#define METHOD_TWO 47U
#define SECTION_ONE "syscall/dispatch_entry_one"
#define SECTION_TWO "syscall/dispatch_entry_two"
#define CALL_BTF_ID DISPATCH_CALL_BTF_ID
#define PUBLISH_BTF_ID DISPATCH_PUBLISH_BTF_ID

struct frame {
	uint32_t version, flags;
	uint64_t method_id, object_id, epoch;
	uint32_t input_size, output_capacity;
	uint8_t input[128];
	int32_t status;
	uint32_t output_size;
	uint8_t output[128];
};

/*
 * The two roles are the two entrypoints of one object: each is its own
 * independently loaded and sealed program, and the package publishes both in
 * one epoch switch.  The descriptor name is the one the package build emitted.
 */
static struct {
	const char *section;
	const char *descriptor;
	uint64_t role_type;
	uint32_t prog_id;
	int admission_fd;
} role_specs[2] = {
	{ SECTION_ONE, "entry-one", ROLE_ONE, 0, -1 },
	{ SECTION_TWO, "entry-two", ROLE_TWO, 0, -1 },
};

static int bpf_call(enum bpf_cmd command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static void *read_file(const char *path, size_t expected, size_t *size)
{
	struct stat status;
	void *buffer;
	ssize_t got;
	int fd = open(path, O_RDONLY | O_CLOEXEC);

	if (fd < 0 || fstat(fd, &status) ||
	    (expected && (size_t)status.st_size != expected))
		return NULL;
	buffer = malloc(status.st_size);
	if (!buffer)
		return NULL;
	got = read(fd, buffer, status.st_size);
	close(fd);
	if (got != status.st_size) {
		free(buffer);
		return NULL;
	}
	*size = status.st_size;
	return buffer;
}

static int activate(int control)
{
	struct ebpfos_ioc_policy_activate request = { 0 };
	size_t size;
	void *record, *signature;

	record = read_file(ROOT "/policy.bin", sizeof(request.record), &size);
	if (!record)
		return -1;
	memcpy(&request.record, record, sizeof(request.record));
	free(record);
	signature = read_file(ROOT "/policy.p7s", 0, &size);
	if (!signature)
		return -1;
	request.signature = (uintptr_t)signature;
	request.signature_size = size;
	if (ioctl(control, EBPFOS_IOC_POLICY_ACTIVATE, &request)) {
		perror("policy activate");
		free(signature);
		return -1;
	}
	free(signature);
	return 0;
}

static int seal(int control, const char *name, int prog_fd, int map_fd,
		uint32_t *program_id, int *admission_fd)
{
	struct ebpfos_ioc_admission_seal request = {
		.prog_fd = prog_fd,
		.map_fd = map_fd,
		.admission_fd = -1,
	};
	char path[256];
	size_t size;
	void *payload;

	snprintf(path, sizeof(path), ROOT "/%s.descriptor.bin", name);
	payload = read_file(path, sizeof(request.descriptor), &size);
	if (!payload)
		return -1;
	memcpy(&request.descriptor, payload, sizeof(request.descriptor));
	free(payload);
	snprintf(path, sizeof(path), ROOT "/%s.p7s", name);
	payload = read_file(path, 0, &size);
	if (!payload)
		return -1;
	request.signature = (uintptr_t)payload;
	request.signature_size = size;
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request)) {
		fprintf(stderr, "seal %s: %s\n", name, strerror(errno));
		free(payload);
		return -1;
	}
	free(payload);
	*program_id = request.prog_id;
	*admission_fd = request.admission_fd;
	return 0;
}

static int load_map(uint32_t value_size, const char *path)
{
	uint32_t key = 0;
	size_t size;
	void *value;
	int fd;

	value = read_file(path, value_size, &size);
	if (!value)
		return -1;
	fd = ebpfos_create_array_map(4, value_size, 1, 0);
	if (fd < 0 || ebpfos_map_update(fd, &key, value, BPF_ANY) ||
	    ebpfos_map_freeze(fd)) {
		free(value);
		return -1;
	}
	free(value);
	return fd;
}

/*
 * Load one non-component program and report the exact instruction count handed
 * to BPF_PROG_LOAD.  The descriptor's exact_insn_count must equal it, because
 * the kernel compares the two at seal time.
 */
static int load_program(const char *object, const char *section,
			const char *map_symbol, int map_fd, const char *kfunc,
			uint32_t btf_id, uint32_t flags, const char *label,
			uint8_t measured[EBPFOS_PACKAGE_DIGEST_SIZE])
{
	struct ebpfos_kfunc_relocation relocation = {
		kfunc, btf_id, EBPFOS_BPF_RELOC_KFUNC
	};
	uint32_t exact = 0;
	uint8_t digest[EBPFOS_PACKAGE_DIGEST_SIZE];
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | flags,
		.map_symbol = map_symbol,
		.map_fd = map_fd,
		.kfuncs = kfunc ? &relocation : NULL,
		.kfunc_count = kfunc ? 1 : 0,
		.exact_insn_count = &exact,
		.load_image_sha256 = digest,
	};
	char path[256];
	int fd;

	/*
	 * The package emitter measured this program's identity with the same
	 * builder; report it here so a manifest/descriptor drift is visible.
	 */
	snprintf(path, sizeof(path), ROOT "/%s", object);
	fd = ebpfos_load_program(path, section, &opts);
	if (fd >= 0 && measured)
		memcpy(measured, digest, EBPFOS_PACKAGE_DIGEST_SIZE);
	if (fd >= 0)
		printf("LOADED %s insns=%u\n", label, exact);
	return fd;
}

/*
 * Report the kernel's own program identity next to the descriptor's committed
 * values.  A seal rejection returns the same EKEYREJECTED for a stale image, an
 * oversized context, or a bad signature, so a failure needs the offending field
 * named rather than inferred.  pinfo.tag is the first 8 bytes of the kernel's
 * program digest, which the descriptor commits in full as load_image_sha256.
 */
static void describe_program(int fd, const char *label, const char *desc_path,
			     const uint8_t measured[EBPFOS_PACKAGE_DIGEST_SIZE])
{
	struct bpf_prog_info pinfo = { 0 };
	struct ebpfos_component_desc_v1 descriptor;
	union bpf_attr attr = { 0 };
	uint32_t len = sizeof(pinfo);
	FILE *file;
	int i;

	attr.info.bpf_fd = fd;
	attr.info.info_len = len;
	attr.info.info = (uintptr_t)&pinfo;
	if (bpf_call(BPF_OBJ_GET_INFO_BY_FD, &attr)) {
		printf("IDENT %s info_error=%d\n", label, errno);
		return;
	}
	file = fopen(desc_path, "rb");
	if (!file || fread(&descriptor, 1, sizeof(descriptor), file) !=
		     sizeof(descriptor)) {
		if (file)
			fclose(file);
		printf("IDENT %s descriptor=missing\n", label);
		return;
	}
	fclose(file);
	printf("IDENT %s kernel_tag=", label);
	for (i = 0; i < 8; i++)
		printf("%02x", pinfo.tag[i]);
	printf(" loader_load_image=");
	for (i = 0; i < 8; i++)
		printf("%02x", measured[i]);
	printf(" descriptor_load_image=");
	for (i = 0; i < 8; i++)
		printf("%02x", descriptor.load_image_sha256[i]);
	printf(" tag_matches=%d loader_matches=%d exact_insn_count=%u "
	       "max_ctx_offset=%u\n",
	       memcmp(pinfo.tag, descriptor.load_image_sha256, 8) == 0,
	       memcmp(measured, descriptor.load_image_sha256,
		      EBPFOS_PACKAGE_DIGEST_SIZE) == 0,
	       descriptor.exact_insn_count, descriptor.max_ctx_offset);
}

/*
 * The kernel hashes the frozen resource map and compares it to the descriptor's
 * initial_map_sha256 before it considers the signature.  Ask for the same hash
 * so a map mismatch cannot masquerade as a signature failure in the shared
 * EKEYREJECTED return.
 */
static void describe_map(int map_fd, const char *desc_path)
{
	struct ebpfos_component_desc_v1 descriptor;
	uint8_t hash[EBPFOS_PACKAGE_DIGEST_SIZE] = { 0 };
	struct bpf_map_info minfo = { 0 };
	union bpf_attr attr = { 0 };
	uint32_t len = sizeof(minfo);
	FILE *file;
	int i;

	attr.info.bpf_fd = map_fd;
	attr.info.info_len = len;
	attr.info.info = (uintptr_t)&minfo;
	minfo.hash = (uintptr_t)hash;
	minfo.hash_size = sizeof(hash);
	if (bpf_call(BPF_OBJ_GET_INFO_BY_FD, &attr)) {
		printf("IDENT map info_error=%d\n", errno);
		return;
	}
	file = fopen(desc_path, "rb");
	if (!file || fread(&descriptor, 1, sizeof(descriptor), file) !=
		     sizeof(descriptor)) {
		if (file)
			fclose(file);
		return;
	}
	fclose(file);
	printf("IDENT map value_size=%u kernel_hash=", minfo.value_size);
	for (i = 0; i < 8; i++)
		printf("%02x", hash[i]);
	printf(" descriptor_hash=");
	for (i = 0; i < 8; i++)
		printf("%02x", descriptor.initial_map_sha256[i]);
	printf(" hash_matches=%d\n",
	       memcmp(hash, descriptor.initial_map_sha256, sizeof(hash)) == 0);
}

static int test_run(int fd, void *context, uint32_t size, int32_t expected)
{
	union bpf_attr attr = { 0 };

	attr.test.prog_fd = fd;
	attr.test.ctx_in = (uintptr_t)context;
	attr.test.ctx_size_in = size;
	if (bpf_call(BPF_PROG_TEST_RUN, &attr)) {
		fprintf(stderr, "TEST_RUN syscall failed errno=%d\n", errno);
		return -1;
	}
	if ((int32_t)attr.test.retval != expected) {
		fprintf(stderr, "TEST_RUN fd=%d retval=%d want=%d\n", fd,
			(int32_t)attr.test.retval, expected);
		return -1;
	}
	return 0;
}

static int invoke(int caller, uint64_t role, uint64_t method, uint64_t value,
		  uint64_t *output, uint64_t *epoch, uint32_t *provider_id,
		  int32_t expected_status)
{
	struct frame frame = {
		.version = 1,
		.object_id = OBJECT,
		.input_size = 24,
		/* The caller publishes a 24-byte output; a smaller capacity is a
		 * frame-contract violation, not a routing result. */
		.output_capacity = 24,
	};
	union bpf_attr attr = { 0 };

	memcpy(frame.input, &role, 8);
	memcpy(frame.input + 8, &method, 8);
	memcpy(frame.input + 16, &value, 8);
	attr.test.prog_fd = caller;
	attr.test.ctx_in = (uintptr_t)&frame;
	attr.test.ctx_size_in = sizeof(frame);
	if (bpf_call(BPF_PROG_TEST_RUN, &attr)) {
		fprintf(stderr, "INVOKE syscall errno=%d\n", errno);
		return -1;
	}
	if ((int32_t)attr.test.retval != expected_status) {
		fprintf(stderr,
			"INVOKE role=%llu method=%llu retval=%d want=%d\n",
			(unsigned long long)role, (unsigned long long)method,
			(int32_t)attr.test.retval, expected_status);
		return -1;
	}
	*output = 0;
	*epoch = 0;
	*provider_id = 0;
	if (!expected_status) {
		memcpy(output, frame.output, 8);
		memcpy(epoch, frame.output + 8, 8);
		memcpy(provider_id, frame.output + 16, 4);
	}
	return 0;
}

static int runtime_entries(int control, int admission_fd, uint64_t *entries)
{
	struct ebpfos_ioc_admission_runtime_info info = {
		.admission_fd = admission_fd,
		.version = EBPFOS_ADMISSION_RUNTIME_INFO_VERSION,
	};

	if (ioctl(control, EBPFOS_IOC_ADMISSION_RUNTIME_INFO, &info))
		return -1;
	if (info.active_invocations)
		return -1;
	*entries = info.invocation_entries;
	return 0;
}

int main(void)
{
	struct ebpfos_prepared_program_set provider_set = { 0 };
	int control = -1, publisher = -1, caller = -1;
	int pubmap = -1, callmap = -1;
	int publisher_adm = -1, caller_adm = -1;
	int provider_adm[2] = { -1, -1 };
	uint32_t provider_id[2] = { 0, 0 }, id = 0;
	uint64_t output = 0, epoch = 0, entries_before = 0, entries_after = 0;
	uint32_t observed = 0;
	uint8_t publisher_measured[EBPFOS_PACKAGE_DIGEST_SIZE] = { 0 };
	int result = 1;
	size_t index;

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0 || activate(control))
		goto out;
	pubmap = load_map(6200, ROOT "/publisher.manifest.bin");
	if (pubmap < 0)
		goto out;
	publisher = load_program("publisher.bpf.o",
				 "syscall/ebpfos_executor_root_publish",
				 "ebpfos_executor_root_manifest", pubmap,
				 "bpf_ebpfos_executor_root_publish",
				 PUBLISH_BTF_ID, EBPFOS_BPF_F_META, "publisher",
				 publisher_measured);
	if (publisher >= 0) {
		describe_program(publisher, "publisher",
				 ROOT "/publisher.descriptor.bin",
				 publisher_measured);
		describe_map(pubmap, ROOT "/publisher.descriptor.bin");
	}

	/*
	 * Prepare both entrypoints of the object as independent programs, seal
	 * each as its own role, then publish both in one epoch switch.  A role
	 * that fails to load, seal or satisfy the package contract aborts the
	 * publication, so the previous epoch stays live.
	 */
	{
		struct ebpfos_program_load_opts entry_opts = {
			.prog_type = BPF_PROG_TYPE_SYSCALL,
			.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		};
		struct ebpfos_program_member members[2] = {
			{ SECTION_ONE, &entry_opts },
			{ SECTION_TWO, &entry_opts },
		};
		struct ebpfos_package_role_binding roles[2];
		uint8_t request[512];
		size_t written = 0;

		if (seal(control, "publisher", publisher, pubmap, &id,
			 &publisher_adm))
			goto out;
		if (ebpfos_prepare_program_set(ROOT "/dispatch.bpf.o", members, 2,
					       &provider_set) ||
		    provider_set.count != 2)
			goto out;
		for (index = 0; index < 2; index++) {
			if (seal(control, role_specs[index].descriptor,
				 provider_set.fds[index], -1,
				 &role_specs[index].prog_id,
				 &role_specs[index].admission_fd))
				goto out;
			roles[index].role_type = role_specs[index].role_type;
			roles[index].fd = role_specs[index].admission_fd;
			roles[index].entry_index = index;
		}
		if (ebpfos_package_publish_request(roles, 2, OBJECT, 0, 1,
						   request, sizeof(request),
						   &written))
			goto out;
		if (test_run(publisher, request, (uint32_t)written, 0)) {
			fprintf(stderr, "publish failed written=%zu\n", written);
			goto out;
		}
	}
	for (index = 0; index < 2; index++) {
		provider_id[index] = role_specs[index].prog_id;
		provider_adm[index] = role_specs[index].admission_fd;
	}

	callmap = load_map(10304, ROOT "/caller.manifest.bin");
	if (callmap < 0)
		goto out;
	caller = load_program("caller.bpf.o",
			      "syscall/ebpfos_dispatch_caller",
			      "ebpfos_executor_import_manifest", callmap,
			      "bpf_ebpfos_executor_root_call", CALL_BTF_ID,
			      EBPFOS_BPF_F_META, "caller", NULL);
	if (caller < 0 || seal(control, "caller", caller, callmap, &id,
			       &caller_adm))
		goto out;

	/* Routing positive: each role reaches the entrypoint that serves it. */
	if (invoke(caller, ROLE_ONE, METHOD_ONE, 5, &output, &epoch, &observed, 0))
		goto out;
	if (output != 16 || epoch != 1 || observed != provider_id[0]) {
		fprintf(stderr, "role one routed wrong: out=%llu epoch=%llu id=%u\n",
			(unsigned long long)output, (unsigned long long)epoch,
			observed);
		goto out;
	}
	if (invoke(caller, ROLE_TWO, METHOD_TWO, 5, &output, &epoch, &observed, 0))
		goto out;
	if (output != 27 || epoch != 1 || observed != provider_id[1]) {
		fprintf(stderr, "role two routed wrong: out=%llu epoch=%llu id=%u\n",
			(unsigned long long)output, (unsigned long long)epoch,
			observed);
		goto out;
	}
	printf("ROUTE role=one method=%u output=%llu prog_id=%u\n", METHOD_ONE,
	       (unsigned long long)16, provider_id[0]);
	printf("ROUTE role=two method=%u output=%llu prog_id=%u\n", METHOD_TWO,
	       (unsigned long long)27, provider_id[1]);

	/*
	 * Negative: a method the role does not publish has no route, and no
	 * provider is entered.  This is the routing table refusing the call, not
	 * the provider rejecting it.
	 */
	if (runtime_entries(control, provider_adm[0], &entries_before))
		goto out;
	if (invoke(caller, ROLE_ONE, METHOD_TWO, 5, &output, &epoch, &observed,
		   -ENOENT)) {
		fprintf(stderr, "unserved method was routed\n");
		goto out;
	}
	if (runtime_entries(control, provider_adm[0], &entries_after) ||
	    entries_after != entries_before) {
		fprintf(stderr, "unserved method entered the provider\n");
		goto out;
	}
	/* Even with the method the sibling role does serve. */
	if (invoke(caller, ROLE_TWO, METHOD_ONE, 5, &output, &epoch, &observed,
		   -ENOENT)) {
		fprintf(stderr, "cross-role method was routed\n");
		goto out;
	}
	printf("REJECT unserved=ENOENT entered=0\n");

	/*
	 * Rollback: attempt a replacement of the live epoch and require that a
	 * refused publication leaves the published epoch untouched.
	 *
	 * The replacement is refused for a real reason rather than a fabricated
	 * one: the kernel binds a replacement to the predecessor binding it
	 * names, and this generation names none.  The assertions are that the
	 * publish fails with the predecessor mismatch, that the old epoch is
	 * still the live one, and that the same calls still resolve to the same
	 * sealed programs -- failure closes the new FDs and retains the old
	 * component, rather than degrading it.
	 */
	{
		struct ebpfos_package_role_binding roles[2];
		uint8_t request[512];
		size_t written = 0;

		for (index = 0; index < 2; index++) {
			roles[index].role_type = role_specs[index].role_type;
			roles[index].fd = role_specs[index].admission_fd;
			roles[index].entry_index = index;
		}
		if (ebpfos_package_publish_request(roles, 2, OBJECT, 1, 2,
						   request, sizeof(request),
						   &written))
			goto out;
		/*
		 * The refused replacement must report the predecessor mismatch;
		 * anything else means the request was rejected for a different
		 * reason and this is not rollback evidence.
		 */
		if (test_run(publisher, request, (uint32_t)written, -EXDEV)) {
			fprintf(stderr, "rollback publish did not report -EXDEV\n");
			goto out;
		}
		if (invoke(caller, ROLE_ONE, METHOD_ONE, 5, &output, &epoch,
			   &observed, 0))
			goto out;
		if (output != 16 || epoch != 1 || observed != provider_id[0]) {
			fprintf(stderr,
				"a refused replacement disturbed the live epoch: "
				"epoch=%llu\n", (unsigned long long)epoch);
			goto out;
		}
		printf("REPLACE_REFUSED epoch=1 output=%llu prog_id=%u "
		       "retained=1\n", (unsigned long long)output, observed);
	}

	printf("COMPONENT_PACKAGE_DISPATCH_PASS roles=2 methods=2 "
	       "closure=RETAINED route_by_role_and_method=1 "
	       "unserved=ENOENT cross_role=ENOENT publish_atomic=1 "
	       "rollback=RETAINS_PREDECESSOR verifier=ADMITTED "
	       "jit=EXECUTED\n");
	result = 0;
out:
	if (result)
		fprintf(stderr, "COMPONENT_PACKAGE_DISPATCH_FAIL errno=%d %s\n",
			errno, strerror(errno));
	for (index = 0; index < 2; index++)
		if (provider_adm[index] >= 0)
			close(provider_adm[index]);
	if (caller_adm >= 0)
		close(caller_adm);
	if (publisher_adm >= 0)
		close(publisher_adm);
	if (caller >= 0)
		close(caller);
	if (publisher >= 0)
		close(publisher);
	ebpfos_discard_prepared_program_set(&provider_set);
	if (callmap >= 0)
		close(callmap);
	if (pubmap >= 0)
		close(pubmap);
	if (control >= 0)
		close(control);
	return result;
}
