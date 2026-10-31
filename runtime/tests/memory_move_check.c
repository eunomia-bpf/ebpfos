// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
struct memory_move_request {
	uint32_t fd, kind;
	uint64_t source, destination, length, match;
};
int main(int argc, char **argv)
{
	FILE *file;
	long size;
	void *code;
	int fd, device, failed = 0;
	uint32_t frame;
	char log[65536] = {};
	struct btf *btf = btf__new_empty();
	struct bpf_func_info function = {};
	struct bpf_prog_info info = {};
	uint32_t info_size = sizeof(info);
	if (argc != 3) return 2;
	frame = strtoul(argv[2], NULL, 10);
	file = fopen(argv[1], "rb");
	if (!file) return 2;
	fseek(file, 0, SEEK_END); size = ftell(file); rewind(file);
	code = malloc(size);
	if (!code || fread(code, 1, size, file) != (size_t)size) return 2;
	fclose(file);
	int integer = btf__add_int(btf, "unsigned long", 8, 0);
	int pointer = btf__add_ptr(btf, 0);
	int proto = btf__add_func_proto(btf, integer);
	btf__add_func_param(btf, "context", pointer);
	function.type_id = btf__add_func(btf, "memory_move_case", BTF_FUNC_GLOBAL, proto);
	if (btf__load_into_kernel(btf)) return 2;
	LIBBPF_OPTS(bpf_prog_load_opts, opts,
		.prog_flags=BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL,
		.prog_btf_fd=btf__fd(btf), .func_info=&function, .func_info_cnt=1,
		.func_info_rec_size=sizeof(function), .trusted_stack_sizes=&frame,
		.trusted_stack_size_cnt=1, .log_level=1, .log_buf=log, .log_size=sizeof(log));
	fd = bpf_prog_load(BPF_PROG_TYPE_RAW_TRACEPOINT, "memory_move", "GPL", code, size / 8, &opts);
	printf("load fd=%d log=%s\n", fd, log);
	if (fd < 0 || bpf_prog_get_info_by_fd(fd, &info, &info_size) ||
	    info.tier != BPF_PROG_TIER_TRUSTED || !info.jited_prog_len) return 1;
	device = open("/dev/memory_move", O_RDWR);
	if (device < 0) return 2;
	const unsigned int offsets[] = {0, 1, 7, 8, 31, 64};
	const unsigned int lengths[] = {0, 1, 7, 8, 1023, 1024, 1025, 4096};
	for (unsigned int kind = 0; kind < 4; kind++) {
		for (unsigned int d = 0; d < sizeof(offsets)/sizeof(*offsets); d++)
		for (unsigned int s = 0; s < sizeof(offsets)/sizeof(*offsets); s++)
		for (unsigned int n = 0; n < (kind == 2 ? sizeof(lengths)/sizeof(*lengths) : 1); n++) {
			struct memory_move_request request = {.fd=fd, .kind=kind,
				.source=offsets[s], .destination=offsets[d], .length=lengths[n]};
			if (ioctl(device, 0, &request) || !request.match) {
				printf("mismatch kind=%u source=%u destination=%u length=%u\n",
					kind, offsets[s], offsets[d], lengths[n]); failed = 1;
			}
		}
		printf("native comparison kind=%u match=%d\n", kind, !failed);
	}
	close(device); close(fd); btf__free(btf); free(code);
	return failed;
}
