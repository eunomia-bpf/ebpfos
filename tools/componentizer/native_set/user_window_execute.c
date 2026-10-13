// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#include "user_window_api.h"

struct engine { int native, fd, map; struct bpf_object *object; };
struct test_case { const char *name; unsigned offset; long count; int nul, nonzero, fault, null; unsigned long address; };
static const struct test_case cases[] = {
	{"empty_null", 0, 0, -1, -1, 0, 1},
	{"empty_fault", 4096, 0, -1, -1, 1, 0},
	{"negative_length", 0, -1, 3, -1, 0, 0},
	{"nul_first", 0, 16, 0, -1, 0, 0},
	{"nul_middle", 0, 16, 5, -1, 0, 0},
	{"nul_last", 0, 16, 15, -1, 0, 0},
	{"nul_after_count", 0, 7, 7, -1, 0, 0},
	{"truncated", 0, 16, -1, -1, 0, 0},
	{"one_byte", 0, 1, -1, -1, 0, 0},
	{"full_destination", 0, 64, -1, -1, 0, 0},
	{"unaligned_one", 1, 16, 6, -1, 0, 0},
	{"unaligned_seven", 7, 16, 10, -1, 0, 0},
	{"all_zero", 3, 17, -1, -2, 0, 0},
	{"nonzero_first", 3, 17, -1, 0, 0, 0},
	{"nonzero_last", 3, 17, -1, 16, 0, 0},
	{"fault_first", 4096, 16, -1, -1, 1, 0},
	{"fault_after_word", 4080, 32, -1, -1, 1, 0},
	{"fault_unaligned", 4093, 16, -1, -1, 1, 0},
	{"nul_before_fault", 4093, 16, 2, -1, 1, 0},
	{"zero_before_fault", 4085, 16, -1, -2, 1, 0},
	{"kernel_address", 0, 0, -1, -1, 0, 0, 0xffff888000000000UL},
	{"noncanonical_address", 0, 0, -1, -1, 0, 0, 0x0000800000000000UL},
};

static int initialize(struct engine *engine, const char *object_path)
{
	if (engine->native) {
		engine->fd = open("/dev/sc_user_window", O_RDWR);
		return engine->fd < 0 ? -errno : 0;
	}
	size_t capacity = 8 << 20;
	char *log = calloc(1, capacity);
	if (!log) return -ENOMEM;
	LIBBPF_OPTS(bpf_object_open_opts, opts,
		.kernel_log_buf = log, .kernel_log_size = capacity, .kernel_log_level = 2);
	engine->object = bpf_object__open_file(object_path, &opts);
	int error = libbpf_get_error(engine->object);
	if (error) { free(log); return error; }
	struct bpf_program *program = bpf_object__find_program_by_name(engine->object, "user_window_entry");
	if (!program) { free(log); return -ENOENT; }
	error = bpf_program__set_flags(program, BPF_F_SLEEPABLE | BPF_F_EBPFOS_COMPONENT);
	struct bpf_map *map;
	bpf_object__for_each_map(map, engine->object) {
		if (bpf_map__is_internal(map))
			error = error ?: bpf_map__set_map_flags(map, bpf_map__map_flags(map) & ~BPF_F_MMAPABLE);
		error = error ?: bpf_map__set_exclusive_program(map, program);
	}
	if (!error) error = bpf_object__load(engine->object);
	FILE *evidence = fopen("/output/window-load.verifier", "w");
	if (evidence) { fputs(log, evidence); fclose(evidence); }
	fprintf(stderr, "DIAGNOSTIC_ADMISSION rc=%d source_admission_claim=false\n", error);
	free(log);
	if (error) return error;
	engine->fd = bpf_program__fd(program);
	engine->map = -1;
	bpf_object__for_each_map(map, engine->object)
		if (strstr(bpf_map__name(map), ".bss") &&
		    bpf_map__value_size(map) == sizeof(struct user_window_observation))
			engine->map = bpf_map__fd(map);
	return engine->map < 0 ? -ENOENT : 0;
}

static int execute(struct engine *engine, struct user_window_ioctl *data)
{
	if (engine->native)
		return ioctl(engine->fd, USER_WINDOW_IOCTL, data) < 0 ? -errno : 0;
	LIBBPF_OPTS(bpf_test_run_opts, options,
		.ctx_in = &data->request, .ctx_size_in = sizeof(data->request));
	int error = bpf_prog_test_run_opts(engine->fd, &options);
	unsigned key = 0;
	if (!error && options.retval) return -EINVAL;
	return error ?: bpf_map_lookup_elem(engine->map, &key, &data->observation);
}

int main(int argc, char **argv)
{
	int reads = argc == 4 && !strcmp(argv[3], "reads");
	int blocks = argc == 4 && !strcmp(argv[3], "blocks");
	int msr = argc == 4 && !strcmp(argv[3], "msr");
	int cpuid = argc == 4 && !strcmp(argv[3], "cpuid");
	if ((!reads && !blocks && !msr && !cpuid && argc != 3) || (strcmp(argv[1], "native") && strcmp(argv[1], "compiled"))) return 2;
	struct engine engine = { .native = !strcmp(argv[1], "native"), .fd = -1, .map = -1 };
	int error = initialize(&engine, argv[2]);
	if (error) { fprintf(stderr, "setup failed: %d\n", error); return 3; }
	if (sysconf(_SC_PAGESIZE) != 4096) return 4;
	unsigned char *memory = mmap(NULL, 8192, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	if (memory == MAP_FAILED) return 5;
	if (reads) printf("seed,");
	printf("case,operation,count,offset,returned,guard_before,guard_after,destination");
	printf(blocks ? ",user_destination\n" : "\n");
	unsigned calls = 0;
	if (cpuid) {
		static const unsigned long leaves[] = {0, 0x100000000UL, 0x80000000UL, 0x80000002UL,
			0x80000003UL, 0x80000004UL, 2, 0xdeadbeefUL};
		for (unsigned seed = 0; seed < 4096; seed++) {
			struct user_window_ioctl data = { .request = { USER_WINDOW_CPUID, leaves[seed % 8], seed % 3 } };
			error = execute(&engine, &data);
			if (error) { fprintf(stderr, "seed=%u execution_rc=%d\n", seed, error); return 8; }
			printf("cpuid_%u,%u,%ld,0,%ld,%016lx,%016lx,", seed, USER_WINDOW_CPUID,
			       data.request.count, data.observation.returned, data.observation.guard_before, data.observation.guard_after);
			for (unsigned i = 0; i < USER_WINDOW_BYTES; i++) printf("%02x", data.observation.destination[i]);
			putchar('\n');
			if (data.observation.guard_before != USER_WINDOW_GUARD || data.observation.guard_after != USER_WINDOW_GUARD) return 9;
			calls++;
		}
		goto done;
	}
	if (msr) {
		static const unsigned long indexes[] = {0xc0000080UL, 0x1c0000080UL, 0xc0000082UL, 0xdeadbeefUL};
		for (unsigned seed = 0; seed < 4096; seed++) {
			struct user_window_ioctl data = { .request = { USER_WINDOW_MSR, indexes[seed % 4], 0 } };
			error = execute(&engine, &data);
			if (error) { fprintf(stderr, "seed=%u execution_rc=%d\n", seed, error); return 8; }
			printf("msr_%u,%u,0,0,%ld,%016lx,%016lx,", seed, USER_WINDOW_MSR,
			       data.observation.returned, data.observation.guard_before, data.observation.guard_after);
			for (unsigned i = 0; i < USER_WINDOW_BYTES; i++) printf("%02x", data.observation.destination[i]);
			putchar('\n');
			if (data.observation.guard_before != USER_WINDOW_GUARD || data.observation.guard_after != USER_WINDOW_GUARD) return 9;
			calls++;
		}
		goto done;
	}
	for (unsigned seed = 0; seed < (reads ? 16u : 1u); seed++)
	for (unsigned test = 0; test < sizeof(cases) / sizeof(cases[0]); test++) {
		const struct test_case *c = &cases[test];
		if (!reads && !blocks && c->address) continue;
		if (blocks && c->count < 0) continue;
		for (unsigned operation = blocks ? USER_WINDOW_BLOCK_TO : reads ? USER_WINDOW_READ_1 : USER_WINDOW_COPY;
		     operation <= (blocks ? USER_WINDOW_BLOCK_FROM : reads ? USER_WINDOW_READ_8 : USER_WINDOW_ZERO); operation++) {
			if (!reads && c->count < 0 && operation != USER_WINDOW_LENGTH) continue;
			if (mprotect(memory + 4096, 4096, PROT_READ | PROT_WRITE)) return 6;
			memset(memory, c->nonzero == -2 ? 0 : 'q', 8192);
			if (reads && c->nonzero != -2)
				for (unsigned byte = 0; byte < 8192; byte++) memory[byte] = (unsigned char)(seed * 17 + byte * 29);
			if (c->nul >= 0) memory[c->offset + c->nul] = 0;
			if (c->nonzero >= 0) {
				memset(memory, 0, 8192);
				memory[c->offset + c->nonzero] = 1;
			}
			if (c->fault && mprotect(memory + 4096, 4096, PROT_NONE)) return 7;
			struct user_window_ioctl data = {
				.request = { operation, c->address ? c->address : c->null ? 0 : (unsigned long)(memory + c->offset), blocks && c->address ? 16 : c->count },
			};
			error = execute(&engine, &data);
			if (error) { fprintf(stderr, "case=%s operation=%u execution_rc=%d\n", c->name, operation, error); return 8; }
			if (reads) printf("%u,", seed);
			printf("%s,%u,%ld,%u,%ld,%016lx,%016lx,", c->name, operation, data.request.count, c->offset,
			       data.observation.returned, data.observation.guard_before, data.observation.guard_after);
			for (unsigned i = 0; i < USER_WINDOW_BYTES; i++) printf("%02x", data.observation.destination[i]);
			if (blocks) {
				putchar(',');
				for (unsigned i = 0; i < USER_WINDOW_BYTES; i++)
					printf("%02x", c->address || c->null || (c->fault && c->offset + i >= 4096) ? 0xdd : memory[c->offset + i]);
			}
			putchar('\n');
			if (data.observation.guard_before != USER_WINDOW_GUARD || data.observation.guard_after != USER_WINDOW_GUARD) return 9;
			calls++;
		}
	}
done:
	fprintf(stderr, "EXECUTION calls=%u source_admission_claim=false\n", calls);
	munmap(memory, 8192);
	if (engine.object) bpf_object__close(engine.object);
	if (engine.native) close(engine.fd);
	return 0;
}
