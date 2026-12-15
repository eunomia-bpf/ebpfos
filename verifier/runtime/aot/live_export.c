// SPDX-License-Identifier: GPL-2.0-only
/* Run the same loaded programs on both sides of the standard JIT export. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sys/stat.h>
#include "../../../runtime/aot/export.h"

extern int smoke(void *);
extern int numeric(void *);
extern int data_reference(void *);

static int sample(int fd, bool socket_input, uint32_t *value)
{
	unsigned char packet[64] = {};
	struct bpf_test_run_opts opts = {
		.sz = sizeof(opts), .data_in = socket_input ? packet : NULL,
		.data_size_in = socket_input ? sizeof(packet) : 0,
	};
	int err = bpf_prog_test_run_opts(fd, &opts);

	*value = opts.retval;
	return err;
}

int main(int argc, char **argv)
{
	struct bpf_program *prog;
	struct bpf_object *object;
	FILE *records;
	int failed = 0;

	if (argc != 3)
		return 2;
	object = bpf_object__open_file(argv[1], NULL);
	if (libbpf_get_error(object))
		return 2;
	if (bpf_object__load(object) || mkdir(argv[2], 0755) || chdir(argv[2]))
		goto error;
	records = fopen("rows.csv", "w");
	if (!records)
		goto error;
	puts("program,before_rc,before,export_rc,after_rc,after,expected");
	bpf_object__for_each_program(prog, object) {
		const char *name = bpf_program__name(prog);
		bool socket_input = bpf_program__type(prog) == BPF_PROG_TYPE_SOCKET_FILTER;
		uint32_t before, after, expected;
		int fd = bpf_program__fd(prog), first, exported, last;

		if (socket_input && !strcmp(name, "smoke"))
			expected = smoke(NULL);
		else if (socket_input && !strcmp(name, "numeric"))
			expected = numeric(NULL);
		else if (socket_input && !strcmp(name, "data_reference"))
			expected = data_reference(NULL);
		else if (bpf_program__type(prog) == BPF_PROG_TYPE_SYSCALL &&
			 (!strcmp(name, "global_symbol") || !strcmp(name, "percpu_symbol") ||
			  !strcmp(name, "helper_addresses")))
			expected = 0;
		else {
			fprintf(stderr, "unexpected program %s\n", name);
			failed = 1;
			break;
		}
		first = sample(fd, socket_input, &before);
		exported = aot_export_fd(fd, name, ".", records);
		last = sample(fd, socket_input, &after);
		printf("%s,%d,%u,%d,%d,%u,%u\n", name, first, before, exported, last, after, expected);
		failed |= first || exported || last || before != expected || after != expected;
	}
	if (fclose(records))
		failed = 1;
	bpf_object__close(object);
	return failed;
error:
	bpf_object__close(object);
	return 2;
}
