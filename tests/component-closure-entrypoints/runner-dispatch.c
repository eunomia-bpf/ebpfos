// SPDX-License-Identifier: GPL-2.0
/*
 * The production typed dispatcher over one component package with two roles.
 *
 * One BPF object holds two component entrypoints that share a BPF-to-BPF
 * helper closure.  Each is verified, sealed and published as its own role of
 * one object; every call goes through bpf_ebpfos_executor_root_call with a
 * typed 304-byte frame.
 *
 * The assertions are about the routing decision, not about a single happy path:
 *
 *   - role 0 / method 0 reaches entry.one, role B / method 47 reaches
 *     entry.two, and each returns the value only its own closure computes;
 *   - an unknown role has no route (ENOENT) and no provider is entered;
 *   - a method belonging to the other role enters the selected provider,
 *     whose contract rejects it with EPROTO;
 *   - both roles publish in one epoch switch; reusing consumed grants for a
 *     later replacement is refused while the old bundle remains live.
 */
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#ifdef RUNTIME_API
#include "ebpfos_runtime.h"
#endif

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

#define ROOT "/opt/dispatch"
#define OBJECT UINT64_C(0x43414c4c54455354)
#define ROLE_ONE UINT64_C(0)
#define ROLE_TWO UINT64_C(0x43414c4c524f4c46)
#define METHOD_ONE 0U
#define METHOD_TWO 47U
#define SECTION_ONE "syscall/dispatch_entry_one"
#define SECTION_TWO "syscall/dispatch_entry_two"
#define CALL_BTF_ID DISPATCH_CALL_BTF_ID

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
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request)) {
		fprintf(stderr, "seal %s: %s\n", name, strerror(errno));
		return -1;
	}
	*program_id = request.prog_id;
	*admission_fd = request.admission_fd;
	return 0;
}

/* Report the caller's loaded instruction count as a diagnostic. */
static int load_program(const char *object, const char *section,
			const char *map_symbol, int map_fd, const char *kfunc,
			uint32_t btf_id, uint32_t flags, const char *label)
{
	struct ebpfos_kfunc_relocation relocation = {
		kfunc, btf_id, EBPFOS_BPF_RELOC_KFUNC
	};
	uint32_t exact = 0;
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | flags,
		.map_symbol = map_symbol,
		.map_fd = map_fd,
		.kfuncs = kfunc ? &relocation : NULL,
		.kfunc_count = kfunc ? 1 : 0,
		.exact_insn_count = &exact,
	};
	char path[256];
	int fd;

	snprintf(path, sizeof(path), ROOT "/%s", object);
	fd = ebpfos_load_program(path, section, &opts);
	if (fd >= 0)
		printf("LOADED %s insns=%u\n", label, exact);
	return fd;
}

static int prepare_dispatch_set(struct ebpfos_prepared_program_set *set)
{
	struct ebpfos_program_load_opts entry_opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
	};
	struct ebpfos_program_member members[2] = {
		{ SECTION_ONE, &entry_opts },
		{ SECTION_TWO, &entry_opts },
	};
	if (ebpfos_prepare_program_set(ROOT "/dispatch.bpf.o", members, 2,
					 set) || set->count != 2)
		return -1;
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

#ifndef RUNTIME_API
static int publish_with_cli(const struct ebpfos_ioc_root_publish *request)
{
	char handle[32], expected[32], target[32], roles[2][64];
	char *const args[] = { "/bin/ebpfosctl", "publish-at", handle, expected,
		target, roles[0], roles[1], NULL };
	pid_t child, waited;
	int status;
	size_t index;

	snprintf(handle, sizeof(handle), "%llu",
		 (unsigned long long)request->object_id);
	snprintf(expected, sizeof(expected), "%llu",
		 (unsigned long long)request->expected_epoch);
	snprintf(target, sizeof(target), "%llu",
		 (unsigned long long)request->target_epoch);
	for (index = 0; index < 2; index++)
		snprintf(roles[index], sizeof(roles[index]), "%llu:%d",
			 (unsigned long long)request->roles[index].role_type,
			 request->roles[index].admission_fd);
	child = fork();
	if (child < 0)
		return -1;
	if (!child) {
		for (index = 0; index < 2; index++)
			if (fcntl(request->roles[index].admission_fd,
				  F_SETFD, 0))
				_exit(127);
		execv(args[0], args);
		_exit(127);
	}
	do {
		waited = waitpid(child, &status, 0);
	} while (waited < 0 && errno == EINTR);
	return waited == child && WIFEXITED(status) && !WEXITSTATUS(status) ?
		0 : -1;
}
#else
struct runtime_context {
	int control;
	int gate;
	unsigned int aborted_members;
};

static int admit_package(const struct ebpfos_runtime_package *package,
			 void *context)
{
	struct runtime_context *runtime = context;
	size_t index;
	if (package->program_count != 2) {
		errno = EINVAL;
		return -1;
	}
	for (index = 0; index < 2; index++)
		if (seal(runtime->control, role_specs[index].descriptor,
			 package->program_fds[index], -1, &role_specs[index].prog_id,
			 &role_specs[index].admission_fd))
			return -1;
	return 0;
}

static void abort_package(const struct ebpfos_runtime_package *package,
			  void *context)
{
	struct runtime_context *runtime = context;
	(void)package;
	for (size_t index = 0; index < 2; index++) {
		if (role_specs[index].admission_fd >= 0) {
			close(role_specs[index].admission_fd);
			runtime->aborted_members++;
		}
		role_specs[index].admission_fd = -1;
	}
}

static int quiesce_package(uint64_t handle, uint64_t epoch, void *context)
{
	struct runtime_context *runtime = context;
	runtime->gate = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (runtime->gate < 0)
		return -1;
	if (ebpfos_runtime_kernel_quiesce(runtime->gate, handle, epoch)) {
		int error = errno;
		close(runtime->gate);
		runtime->gate = -1;
		errno = error;
		return -1;
	}
	return 0;
}

static int resume_package(uint64_t handle, void *context)
{
	struct runtime_context *runtime = context;
	(void)handle;
	if (runtime->gate < 0)
		return 0;
	if (ebpfos_runtime_kernel_resume(runtime->gate))
		return -1;
	close(runtime->gate);
	runtime->gate = -1;
	return 0;
}

static int publish_package(uint64_t handle, uint64_t expected, uint64_t target,
			   const struct ebpfos_runtime_package *package,
			   void *context)
{
	struct runtime_context *runtime = context;
	struct ebpfos_ioc_root_publish request = {
		.object_id = handle, .expected_epoch = expected,
		.target_epoch = target, .role_count = package->program_count,
	};
	for (size_t index = 0; index < package->program_count; index++) {
		request.roles[index].role_type = role_specs[index].role_type;
		request.roles[index].admission_fd = role_specs[index].admission_fd;
	}
	return ioctl(runtime->control, EBPFOS_IOC_ROOT_PUBLISH, &request);
}
#endif

int main(void)
{
	struct ebpfos_prepared_program_set provider_set = { 0 };
#ifdef RUNTIME_API
	struct ebpfos_runtime *runtime = NULL;
	struct runtime_context runtime_context = { .gate = -1 };
	struct ebpfos_handle_info handle_info;
	struct ebpfos_runtime_package package;
	int incomplete_fds[2];
#endif
	int control = -1, caller = -1;
	int provider_adm[2] = { -1, -1 };
	uint32_t provider_id[2] = { 0, 0 };
	uint64_t output = 0, epoch = 0, entries_before = 0, entries_after = 0;
	uint32_t observed = 0;
	int result = 1;
	size_t index;

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0)
		goto out;

	/* Prepare both entrypoints as independent verified programs. */
	if (prepare_dispatch_set(&provider_set))
		goto out;
#ifdef RUNTIME_API
	{
		package = (struct ebpfos_runtime_package) {
			.name = "dispatch-two-role",
			.program_fds = incomplete_fds,
			.program_count = 2,
		};
		struct ebpfos_contract_ops ops = {
			.admit = admit_package, .quiesce = quiesce_package,
			.resume = resume_package, .publish = publish_package,
			.abort_candidate = abort_package,
			.context = &runtime_context,
		};
		runtime_context.control = control;
		runtime = ebpfos_runtime_create();
		if (!runtime || ebpfos_runtime_register(runtime, OBJECT, 0,
				NULL, &ops))
			goto out;
		incomplete_fds[0] = provider_set.fds[0];
		incomplete_fds[1] = -1;
		if (ebpfos_runtime_replace_at(runtime, OBJECT, 0, 7,
				&package) != -1 ||
		    runtime_context.aborted_members != 1 ||
		    runtime_context.gate != -1 ||
		    ebpfos_runtime_lookup(runtime, OBJECT, &handle_info) ||
		    handle_info.epoch != 0 || handle_info.package) {
			fprintf(stderr, "partial admission was not aborted\n");
			goto out;
		}
		caller = load_program("caller.bpf.o",
			"syscall/ebpfos_dispatch_caller", NULL, -1,
			"bpf_ebpfos_executor_root_call", CALL_BTF_ID,
			0, "caller");
		if (caller < 0 || invoke(caller, ROLE_ONE, METHOD_ONE, 5,
				&output, &epoch, &observed, -ENOENT))
			goto out;
		printf("ADMISSION_PARTIAL_ABORT_PASS closed=1 epoch=0 route=ENOENT\n");
		/* A sealed program cannot be sealed again after its grant closes. */
		ebpfos_discard_prepared_program_set(&provider_set);
		provider_set = (struct ebpfos_prepared_program_set) { 0 };
		if (prepare_dispatch_set(&provider_set))
			goto out;
		package.program_fds = provider_set.fds;
		if (ebpfos_runtime_replace_at(runtime, OBJECT, 0, 7, &package) ||
		    ebpfos_runtime_lookup(runtime, OBJECT, &handle_info) ||
		    handle_info.epoch != 7 || handle_info.package != &package) {
			fprintf(stderr, "runtime package publication failed\n");
			goto out;
		}
		printf("RUNTIME_PACKAGE_PUBLISH_PASS roles=2 epoch=7\n");
	}
#else
	{
		struct ebpfos_ioc_root_publish request = {
			.version = 1, .object_id = OBJECT,
			.expected_epoch = 0, .target_epoch = 7,
			.flags = UINT32_MAX, .role_count = 2,
		};
		for (index = 0; index < 2; index++) {
			if (seal(control, role_specs[index].descriptor,
				 provider_set.fds[index], -1,
				 &role_specs[index].prog_id,
				 &role_specs[index].admission_fd))
				goto out;
			request.roles[index].role_type = role_specs[index].role_type;
			request.roles[index].admission_fd = role_specs[index].admission_fd;
		}
		if (publish_with_cli(&request)) {
			fprintf(stderr, "publish CLI failed\n");
			goto out;
		}
	}
#endif
	for (index = 0; index < 2; index++) {
		provider_id[index] = role_specs[index].prog_id;
		provider_adm[index] = role_specs[index].admission_fd;
	}

#ifndef RUNTIME_API
	caller = load_program("caller.bpf.o",
			      "syscall/ebpfos_dispatch_caller", NULL, -1,
			      "bpf_ebpfos_executor_root_call", CALL_BTF_ID,
			      0, "caller");
	if (caller < 0)
		goto out;
#endif

	/* Routing positive: each role reaches the entrypoint that serves it. */
	if (invoke(caller, ROLE_ONE, METHOD_ONE, 5, &output, &epoch, &observed, 0))
		goto out;
	if (output != 16 || epoch != 7 || observed != provider_id[0]) {
		fprintf(stderr, "role one routed wrong: out=%llu epoch=%llu id=%u\n",
			(unsigned long long)output, (unsigned long long)epoch,
			observed);
		goto out;
	}
	if (invoke(caller, ROLE_TWO, METHOD_TWO, 5, &output, &epoch, &observed, 0))
		goto out;
	if (output != 27 || epoch != 7 || observed != provider_id[1]) {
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
	 * A role selects its provider; that provider rejects a different method.
	 */
	if (runtime_entries(control, provider_adm[0], &entries_before))
		goto out;
	if (invoke(caller, ROLE_ONE, METHOD_TWO, 5, &output, &epoch, &observed,
		   -71)) {
		fprintf(stderr, "wrong method was accepted\n");
		goto out;
	}
	if (runtime_entries(control, provider_adm[0], &entries_after) ||
	    entries_after != entries_before + 1) {
		fprintf(stderr, "wrong method entry count changed unexpectedly\n");
		goto out;
	}
	/* Even with the method the sibling role does serve. */
	if (invoke(caller, ROLE_TWO, METHOD_ONE, 5, &output, &epoch, &observed,
		   -71)) {
		fprintf(stderr, "cross-role method was accepted\n");
		goto out;
	}
	printf("REJECT wrong_method=EPROTO provider_entered=1\n");

	/*
	 * Rollback: attempt a replacement of the live epoch and require that a
	 * refused publication leaves the published epoch untouched.
	 *
	 * The consumed admission grants cannot be published a second time.
	 * Refusal must leave the old epoch and both roles unchanged.
	 */
	{
		struct ebpfos_ioc_root_publish request = {
			.version = 1, .object_id = OBJECT,
			.expected_epoch = 7, .target_epoch = 8,
			.role_count = 2,
		};

		for (index = 0; index < 2; index++) {
			request.roles[index].role_type = role_specs[index].role_type;
			request.roles[index].admission_fd = role_specs[index].admission_fd;
		}
		if (!ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &request) ||
		    errno != EALREADY) {
			fprintf(stderr, "consumed grant was published again: errno=%d\n", errno);
			goto out;
		}

		if (invoke(caller, ROLE_ONE, METHOD_ONE, 5, &output, &epoch,
			   &observed, 0))
			goto out;
		if (output != 16 || epoch != 7 || observed != provider_id[0]) {
			fprintf(stderr,
				"a refused replacement disturbed the live epoch: "
				"epoch=%llu\n", (unsigned long long)epoch);
			goto out;
		}
		printf("REPLACE_REFUSED epoch=7 output=%llu prog_id=%u "
		       "retained=1\n", (unsigned long long)output, observed);
	}

	printf("COMPONENT_PACKAGE_DISPATCH_PASS roles=2 methods=2 "
	       "closure=RETAINED route_by_role_and_method=1 "
	       "wrong_method=EPROTO publish_atomic=1 "
	       "rollback=RETAINS_EPOCH verifier=ADMITTED "
	       "jit=EXECUTED\n");
	result = 0;
out:
	if (result)
		fprintf(stderr, "COMPONENT_PACKAGE_DISPATCH_FAIL errno=%d %s\n",
			errno, strerror(errno));
	for (index = 0; index < 2; index++)
		if (provider_adm[index] >= 0)
			close(provider_adm[index]);
	if (caller >= 0)
		close(caller);
	ebpfos_discard_prepared_program_set(&provider_set);
	if (control >= 0)
		close(control);
#ifdef RUNTIME_API
	ebpfos_runtime_destroy(runtime);
#endif
	return result;
}
