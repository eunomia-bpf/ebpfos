// SPDX-License-Identifier: GPL-2.0-only
// Opens and loads one caller; never attaches or calls BPF_PROG_TEST_RUN.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <linux/capability.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int drop_boot_capability(void)
{
	struct __user_cap_header_struct header = { .version = _LINUX_CAPABILITY_VERSION_3 };
	struct __user_cap_data_struct data[_LINUX_CAPABILITY_U32S_3] = {};
	unsigned int index = CAP_TO_INDEX(CAP_SYS_BOOT), bit = CAP_TO_MASK(CAP_SYS_BOOT);

	if (syscall(SYS_capget, &header, data))
		return -1;
	data[index].effective &= ~bit;
	data[index].permitted &= ~bit;
	return syscall(SYS_capset, &header, data);
}

int main(int argc, char **argv)
{
	if (argc != 6) {
		fprintf(stderr, "usage: %s OBJECT PREFIX accept|reject DIAGNOSTIC component|ordinary|component-no-boot\n", argv[0]);
		return 2;
	}
	if (!strcmp(argv[5], "component-no-boot") && drop_boot_capability()) {
		perror("drop CAP_SYS_BOOT");
		return 2;
	}
	size_t capacity = 8 * 1024 * 1024;
	char *buffer = calloc(1, capacity);
	if (!buffer)
		return 2;
	LIBBPF_OPTS(bpf_object_open_opts, opts,
		.kernel_log_buf = buffer, .kernel_log_size = capacity, .kernel_log_level = 2);
	struct bpf_object *object = bpf_object__open_file(argv[1], &opts);
	int rc = libbpf_get_error(object);
	const char *stage = "open";
	if (!rc) {
		struct bpf_program *prog;
		bpf_object__for_each_program(prog, object) {
			unsigned int flags = bpf_program__flags(prog);
			flags |= BPF_F_SLEEPABLE | BPF_F_EBPFOS_COMPONENT;
			if (!strcmp(argv[5], "ordinary"))
				flags &= ~BPF_F_EBPFOS_COMPONENT;
			else if (strcmp(argv[5], "component") && strcmp(argv[5], "component-no-boot"))
				return 2;
			rc = bpf_program__set_flags(prog, flags);
			if (rc)
				break;
		}
	}
	if (!rc) {
		stage = "load";
		rc = bpf_object__load(object);
	}
	int saved_errno = rc ? errno : 0;
	char path[4096];
	snprintf(path, sizeof(path), "%s.verifier", argv[2]);
	FILE *log = fopen(path, "w");
	if (!log)
		return 2;
	fwrite(buffer, 1, strnlen(buffer, capacity), log);
	fclose(log);
	int expected_accept = !strcmp(argv[3], "accept");
	int diagnostic = !*argv[4] || strstr(buffer, argv[4]) != NULL;
	int pass = !strcmp(stage, "load") && (rc == 0) == expected_accept && diagnostic;
	snprintf(path, sizeof(path), "%s.json", argv[2]);
	FILE *row = fopen(path, "w");
	if (!row)
		return 2;
	fprintf(row, "{\"rc\":%d,\"errno\":%d,\"stage\":\"%s\",\"expected\":\"%s\","
		"\"diagnostic_matched\":%s,\"pass\":%s,\"executed\":false}\n",
		rc, saved_errno, stage, argv[3], diagnostic ? "true" : "false", pass ? "true" : "false");
	fclose(row);
	printf("%s %s rc=%d stage=%s executed=false\n", argv[1], pass ? "PASS" : "FAIL", rc, stage);
	if (!libbpf_get_error(object))
		bpf_object__close(object);
	free(buffer);
	return pass ? 0 : 1;
}
