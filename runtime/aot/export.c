// SPDX-License-Identifier: GPL-2.0-only
/* Run the image's own verifier/fixups and x86 JIT in the build guest. */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <linux/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include "../../kernel/include/uapi/linux/bpf_aot.h"

#include "export.h"

int main(int argc, char **argv)
{
	struct bpf_object_open_opts opts = { .sz = sizeof(opts) };
	struct bpf_program *program;
	struct bpf_object *object;
	FILE *records;
	char path[1024], log[1024 * 1024];
	int err, result = 0;

	if (argc != 3) {
		fprintf(stderr, "usage: %s input.bpf.o output-directory\n", argv[0]);
		return 2;
	}
	mkdir(argv[2], 0755);
	opts.kernel_log_buf = log;
	opts.kernel_log_size = sizeof(log);
	opts.kernel_log_level = 1;
	object = bpf_object__open_file(argv[1], &opts);
	if (libbpf_get_error(object))
		return 1;
	err = bpf_object__load(object);
	snprintf(path, sizeof(path), "%s/verifier.log", argv[2]);
	records = fopen(path, "w");
	if (records) { fputs(log, records); fclose(records); }
	if (err) {
		fprintf(stderr, "normal verifier/load: %d\n", err);
		bpf_object__close(object);
		return 1;
	}
	snprintf(path, sizeof(path), "%s/objects.csv", argv[2]);
	records = fopen(path, "w");
	if (!records)
		return 1;
	fprintf(records, "program,index,function,tier,error,file,bytes,jit_error\n");
	bpf_object__for_each_program(program, object) {
		if (aot_export_fd(bpf_program__fd(program), bpf_program__name(program), argv[2], records))
			result = 1;
	}
	fclose(records);
	bpf_object__close(object);
	return result;
}
