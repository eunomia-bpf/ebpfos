// SPDX-License-Identifier: GPL-2.0
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/bpf_aot.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

struct asmjit_request {
	uint32_t fd, pattern, enabled, reserved;
	uint64_t input, native, actual, before, after, scratch;
};

static unsigned char *read_file(const char *name, size_t *size)
{
	FILE *file = fopen(name, "rb");
	unsigned char *data;
	long length;

	if (!file)
		return NULL;
	fseek(file, 0, SEEK_END);
	length = ftell(file);
	rewind(file);
	data = malloc(length);
	if (data && fread(data, 1, length, file) != (size_t)length) {
		free(data);
		data = NULL;
	}
	fclose(file);
	*size = length;
	return data;
}

static int prepare_object(struct bpf_program *program, struct bpf_prog_load_opts *opts, long cookie)
{
	static uint32_t frame;

	opts->prog_flags = BPF_F_EBPFOS_COMPONENT | BPF_F_TRUSTED_KERNEL;
	opts->trusted_stack_sizes = &frame;
	opts->trusted_stack_size_cnt = 1;
	return 0;
}

static int check_object(const char *directory, int device)
{
	struct libbpf_prog_handler_opts handler = {
		.sz = sizeof(handler), .prog_prepare_load_fn = prepare_object,
	};
	struct bpf_object *object;
	struct bpf_program *program;
	struct bpf_prog_info info = {};
	uint32_t length = sizeof(info);
	struct asmjit_request request = { .pattern = 2, .input = 19 };
	char filename[512];
	int id, err;

	id = libbpf_register_prog_handler("raw_tp/asmjit", BPF_PROG_TYPE_RAW_TRACEPOINT, 0, &handler);
	if (id < 0)
		return 1;
	snprintf(filename, sizeof(filename), "%s/object.bpf.o", directory);
	object = bpf_object__open_file(filename, NULL);
	err = libbpf_get_error(object);
	if (err)
		goto unregister;
	err = bpf_object__load(object);
	if (err)
		goto close;
	program = bpf_object__next_program(object, NULL);
	if (!program) {
		err = -ENOENT;
		goto close;
	}
	request.fd = bpf_program__fd(program);
	err = bpf_prog_get_info_by_fd(request.fd, &info, &length);
	if (!err)
		err = ioctl(device, 0, &request);
	if (!err && (info.tier != BPF_PROG_TIER_TRUSTED || request.native != request.actual))
		err = -EINVAL;
	printf("object-loader tier=%u native=%llu actual=%llu status=%d\n", info.tier,
		(unsigned long long)request.native, (unsigned long long)request.actual, err);
close:
	bpf_object__close(object);
unregister:
	libbpf_unregister_prog_handler(id);
	return !!err;
}

int main(int argc, char **argv)
{
	unsigned int pattern;
	int device, failed = 0;
	int expect_jit_rejection = argc == 3 && !strcmp(argv[2], "--jit-reject");

	if (argc != 2 && !expect_jit_rejection)
		return 2;
	setvbuf(stdout, NULL, _IONBF, 0);
	device = expect_jit_rejection ? -1 : open("/dev/asmjit", O_RDWR);
	if (device < 0 && !expect_jit_rejection) {
		perror("open /dev/asmjit");
		return 2;
	}
	for (pattern = 0; pattern < 6; pattern++) {
		char filename[512], log[32768] = {};
		unsigned char *records, *code;
		size_t record_size, code_size;
		uint32_t stack = 0, info_size;
		struct bpf_prog_info info = {};
		struct bpf_func_info function = { .insn_off = 0 };
		struct btf *btf = btf__new_empty();
		int integer, pointer, proto;
		int fd, normal, enabled;
		LIBBPF_OPTS(bpf_prog_load_opts, opts,
			.prog_flags = BPF_F_EBPFOS_COMPONENT,
			.log_level = 1, .log_buf = log, .log_size = sizeof(log));

		snprintf(filename, sizeof(filename), "%s/%u.records", argv[1], pattern);
		records = read_file(filename, &record_size);
		snprintf(filename, sizeof(filename), "%s/%u.insns", argv[1], pattern);
		code = read_file(filename, &code_size);
		if (!records || !code)
			return 2;
		integer = btf__add_int(btf, "int", 4, BTF_INT_SIGNED);
		pointer = btf__add_ptr(btf, 0);
		proto = btf__add_func_proto(btf, integer);
		if (btf__add_func_param(btf, "ctx", pointer))
			return 2;
		snprintf(filename, sizeof(filename), "asmjit_pattern%u", pattern);
		function.type_id = btf__add_func(btf, filename, BTF_FUNC_GLOBAL, proto);
		if (btf__load_into_kernel(btf))
			return 2;
		opts.prog_btf_fd = btf__fd(btf);
		opts.func_info = &function;
		opts.func_info_cnt = 1;
		opts.func_info_rec_size = sizeof(function);
		opts.native_seqs = records;
		opts.native_seqs_size = record_size;
		normal = bpf_prog_load(BPF_PROG_TYPE_RAW_TRACEPOINT, "asmjit", "GPL",
			(const struct bpf_insn *)code, code_size / 8, &opts);
		printf("normal pattern=%u fd=%d errno=%d log=%s\n", pattern, normal, errno, log);
		if (normal >= 0 || !strstr(log, "native sequence requires the privileged trusted kernel tier")) {
			failed = 1;
			if (normal >= 0)
				close(normal);
		}
		memset(log, 0, sizeof(log));
		opts.prog_flags |= BPF_F_TRUSTED_KERNEL;
		opts.trusted_stack_sizes = &stack;
		opts.trusted_stack_size_cnt = 1;
		fd = bpf_prog_load(BPF_PROG_TYPE_RAW_TRACEPOINT, "asmjit", "GPL",
			(const struct bpf_insn *)code, code_size / 8, &opts);
		printf("trusted pattern=%u fd=%d errno=%d log=%s\n", pattern, fd, errno, log);
		if (expect_jit_rejection) {
			/* The guest also checks the JIT's diagnostic. A generic load
			 * failure alone does not establish which stage rejected it.
			 */
			failed |= fd >= 0;
			if (fd >= 0)
				close(fd);
			btf__free(btf);
			free(records);
			free(code);
			if (device >= 0)
				close(device);
			return failed;
		}
		if (fd < 0) {
			failed = 1;
			goto next;
		}
		info_size = sizeof(info);
		if (bpf_prog_get_info_by_fd(fd, &info, &info_size) ||
		    info.tier != BPF_PROG_TIER_TRUSTED) {
			fprintf(stderr, "trusted tier query failed, tier=%u\n", info.tier);
			failed = 1;
		}
		printf("tier pattern=%u tier=%u jited=%u\n", pattern, info.tier, info.jited_prog_len);
		if (pattern == 5 && ioctl(device, 1, 0))
			failed = 1;
		for (enabled = 0; enabled < (pattern == 0 || pattern == 5 ? 3 : 1); enabled++) {
			struct asmjit_request request = {
				.fd = fd, .pattern = pattern, .enabled = enabled == 1,
				.input = pattern == 2 ? 19 : 0,
			};
			int result = ioctl(device, 0, &request);
			int match = !result && (uint32_t)request.native == request.actual &&
				(pattern != 4 || (uint32_t)request.native == (uint32_t)-14) &&
				!((request.before ^ request.after) & 512) &&
				request.scratch == 0x123456789abcdef0ULL;

			printf("compare pattern=%u enabled=%u rc=%d input=%llx native=%llu actual=%llu irq=%u scratch=%llx match=%d\n",
				pattern, request.enabled, result,
				(unsigned long long)request.input,
				(unsigned long long)request.native, (unsigned long long)request.actual,
				(unsigned int)((request.before ^ request.after) & 512),
				(unsigned long long)request.scratch, match);
			failed |= !match;
		}
		{
			struct bpf_aot_request export = {};
			struct bpf_prog_info exported = { .aot_request = (uintptr_t)&export };
			uint32_t length = sizeof(exported);
			void *object;
			FILE *file;

			if (bpf_prog_get_info_by_fd(fd, &exported, &length)) {
				perror("export size");
				failed = 1;
				goto exported_done;
			}
			object = calloc(1, exported.aot_size);
			exported = (struct bpf_prog_info){ .aot_request = (uintptr_t)&export,
				.aot_size = exported.aot_size, .aot_elf = (uintptr_t)object };
			length = sizeof(exported);
			if (!object || bpf_prog_get_info_by_fd(fd, &exported, &length)) {
				perror("export object");
				failed = 1;
				free(object);
				goto exported_done;
			}
			snprintf(filename, sizeof(filename), "/output/pattern%u.o", pattern);
			file = fopen(filename, "wb");
			if (!file || fwrite(object, 1, exported.aot_size, file) != exported.aot_size)
				failed = 1;
			if (file)
				fclose(file);
			free(object);
			printf("export pattern=%u bytes=%u\n", pattern, exported.aot_size);
		}
exported_done:
		close(fd);
next:
		btf__free(btf);
		free(records);
		free(code);
	}
	failed |= check_object(argv[1], device);
	close(device);
	return failed;
}
