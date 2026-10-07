/* SPDX-License-Identifier: GPL-2.0-only */
/* Measurement only: report source bodies in each stock-verified program. */
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <linux/btf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

static char verifier_log[4 * 1024 * 1024];
int main(int argc, char **argv)
{
	LIBBPF_OPTS(bpf_object_open_opts, opts,
		.kernel_log_buf = verifier_log,
		.kernel_log_size = sizeof(verifier_log), .kernel_log_level = 1);
	if (argc != 2) return 2;
	struct bpf_object *object = bpf_object__open_file(argv[1], &opts);
	if (!object || libbpf_get_error(object)) return 1;
	int status = bpf_object__load(object);
	FILE *log = fopen("/verifier.log", "w");
	if (log) { fputs(verifier_log, log); fclose(log); }
	if (status) {
		printf("LOAD_REJECT status=%d errno=%d\n", status, errno);
		bpf_object__close(object); return 1;
	}
	struct bpf_program *program;
	struct btf *btf = bpf_object__btf(object);
	bpf_object__for_each_program(program, object) {
		struct bpf_prog_info info = {};
		unsigned int size = sizeof(info);
		int fd = bpf_program__fd(program);
		if (bpf_obj_get_info_by_fd(fd, &info, &size)) { perror("program-info"); return 1; }
		unsigned int count = info.nr_func_info;
		struct bpf_func_info *functions = calloc(count, sizeof(*functions));
		if (!count || !functions) { fprintf(stderr, "missing function info count=%u\n", count); return 1; }
		memset(&info, 0, sizeof(info));
		info.nr_func_info = count;
		info.func_info = (uintptr_t)functions;
		info.func_info_rec_size = sizeof(*functions);
		if (bpf_obj_get_info_by_fd(fd, &info, &size)) { perror("function-info"); free(functions); return 1; }
		printf("PROGRAM %s functions=%u jited=%u\n",
			bpf_program__name(program), info.nr_func_info, info.jited_prog_len);
		for (unsigned int i = 0; i < info.nr_func_info; ++i) {
			const struct btf_type *type = btf__type_by_id(btf, functions[i].type_id);
			if (!type || !btf_is_func(type)) { free(functions); return 1; }
			const char *name = btf__name_by_offset(btf, type->name_off);
			if (!name || !*name) { free(functions); return 1; }
			printf("VERIFIED_BODY %s %s offset=%u\n", bpf_program__name(program),
				name, functions[i].insn_off);
		}
		free(functions);
	}
	bpf_object__close(object);
	puts("LOAD_COMPLETE");
	return 0;
}
