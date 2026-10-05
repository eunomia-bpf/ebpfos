// SPDX-License-Identifier: GPL-2.0-only
#define main unused_typed_runner_main
#include "../i-indirect/typed-entry/run.c"
#undef main

int main(int argc, char **argv)
{
	int ctl = open("/dev/ebpfos", O_RDWR);
	unsigned long long role;

	setbuf(stdout, NULL);
	require(argc == 7 && ctl >= 0, "usage ROLE AMBIGUOUS WIDTH PARAMETER STATIC ROOT");
	role = strtoull(argv[1], NULL, 0);
	for (int i = 2; i < argc; i++) {
		int admission = load_provider(ctl, argv[i], 96);
		struct ebpfos_ioc_root_publish publish = {.version = 1,
			.object_id = I_TYPED_OBJECT, .target_epoch = 1, .role_count = 1,
			.roles = {{.admission_fd = admission, .role_type = role}}};
		int result = ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &publish);

		require(result == -1 && errno == EPROTOTYPE, "refuse invalid typed export");
		printf("LK_TYPED_EXPORT_REFUSED object=%s errno=%d\n", argv[i], errno);
		close(admission);
	}
	close(ctl);
	puts("LK_TYPED_EXPORT_REFUSALS_PASS controls=5");
	return 0;
}
