// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#define main unused_typed_runner_main
#include "../../i-indirect/typed-entry/run.c"
#undef main
#include <sched.h>

int main(int argc, char **argv)
{
	unsigned long long role;
	int ctl, admission;
	uint64_t calls = 0;

	require(argc == 1 || argc == 3, "usage OBJECT ROLE");
	setbuf(stdout, NULL);
	const char *path = argc == 3 ? argv[1] : "/provider.o";
	if (argc == 3) role = strtoull(argv[2], NULL, 0);
	else {
		FILE *file = fopen("/role", "r");
		require(file && fscanf(file, "%llu", &role) == 1, "compiler role");
		fclose(file);
	}
	ctl = open("/dev/ebpfos", O_RDWR);
	device = open("/dev/i-typed", O_RDWR);
	require(ctl >= 0 && device >= 0, "devices");
	admission = load_provider(ctl, path, 96);
	struct ebpfos_ioc_root_publish publish = {.version = 1,
		.object_id = I_TYPED_OBJECT, .target_epoch = 1, .role_count = 1,
		.roles = {{.admission_fd = admission, .role_type = role}}};
	require(!ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &publish), "publish");
	require(!ioctl(device, I_TYPED_BIND), "bind actual native entry");
	for (unsigned cpu = 0; cpu < 4; cpu++) {
		cpu_set_t mask;
		CPU_ZERO(&mask); CPU_SET(cpu, &mask);
		require(!sched_setaffinity(0, sizeof(mask), &mask), "affinity");
#ifdef P_LARGE_ITERATORS
		const uint64_t limits[] = {0, 1, 8388607, 8388608, 8388609,
					 16777217, 25165837};
		for (unsigned i = 0; i < sizeof(limits) / sizeof(*limits); i++) {
			struct i_typed_sample sample = {
				.words = {limits[i], 1234567 + i, 7654321 - i}};
			require(!ioctl(device, I_TYPED_SAMPLE, &sample), "large iterator call");
			require(sample.result == sample.oracle, "large iterator native result");
			++calls;
		}
#else
		compare(2500);
		calls += 2500;
#endif
	}
	struct i_typed_sample result = stats();
	require(result.compiled == calls && !result.fallback, "compiled calls without fallback");
	struct ebpfos_ioc_admission_runtime_info info = {.admission_fd = admission};
	require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_RUNTIME_INFO, &info), "binding info");
	require(info.invocation_entries == calls && !info.active_invocations, "lease per logical call");
	printf("P_SOURCE_CALLER_KVM_PASS calls=%llu cpus=4 caller=original loops=complete fallbacks=0 leases=once"
#ifdef P_LARGE_ITERATORS
	       " iterators=large"
#endif
	       "\n",
	       (unsigned long long)calls);
	return 0;
}
