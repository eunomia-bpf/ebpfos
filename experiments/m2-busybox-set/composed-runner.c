// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#define ROLE UINT64_C(0x4d32434f4d504f53)
#define OBJECT_BASE UINT64_C(0x4d32434f4d500000)
#define IRQ_ABI_ID UINT64_C(0x454243414c4c0002)
#define COMPONENT_FLAG (1U << 10)
#ifndef COMPOSED_COMMAND
#define COMPOSED_COMMAND "/bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello'"
#endif
#define TRACE "/sys/kernel/tracing/"

struct provider {
	char name[64];
	struct bpf_object *object;
	int admission_fd;
	struct ebpfos_ioc_function_route route;
	uint64_t before;
	uint64_t before_fallbacks;
	uint64_t before_native_imports;
	int active;
};

#define MAX_PROVIDERS 256
static struct provider providers[MAX_PROVIDERS];
static size_t provider_count;
static char verifier_log[4 * 1024 * 1024];

static int load_provider_names(void)
{
	FILE *file = fopen("/opt/providers.txt", "r");
	char line[128];

	if (!file)
		return -1;
	while (fgets(line, sizeof(line), file)) {
		size_t length = strcspn(line, "\r\n");

		if (!length || length >= sizeof(providers[0].name) ||
		    provider_count == MAX_PROVIDERS) {
			fclose(file);
			return -1;
		}
		memcpy(providers[provider_count].name, line, length);
		providers[provider_count].name[length] = 0;
		providers[provider_count].admission_fd = -1;
		provider_count++;
	}
	fclose(file);
	return provider_count ? 0 : -1;
}

static int write_text(const char *path, const char *value)
{
	int fd = open(path, O_WRONLY | O_CLOEXEC);
	size_t length = strlen(value);
	int result;
	if (fd < 0)
		return -1;
	result = write(fd, value, length) == (ssize_t)length ? 0 : -1;
	close(fd);
	return result;
}

static int command_output(char *output, size_t capacity)
{
	FILE *pipe = popen(COMPOSED_COMMAND, "r");
	size_t used = 0;
	int status;
	if (!pipe)
		return -1;
	while (used + 1 < capacity) {
		size_t n = fread(output + used, 1, capacity - used - 1, pipe);
		used += n;
		if (!n)
			break;
	}
	output[used] = 0;
	status = pclose(pipe);
	return status == 0 ? (int)used : -1;
}

static int trace_entries(uint64_t *total)
{
	int cpu;
	*total = 0;
	for (cpu = 0; cpu < 4; cpu++) {
		char path[96], line[160];
		unsigned long long entries = 0, overrun = 0, commit = 0, dropped = 0;
		FILE *file;
		snprintf(path, sizeof(path), TRACE "per_cpu/cpu%d/stats", cpu);
		file = fopen(path, "r");
		if (!file)
			return -1;
		while (fgets(line, sizeof(line), file)) {
			sscanf(line, "entries: %llu", &entries);
			sscanf(line, "overrun: %llu", &overrun);
			sscanf(line, "commit overrun: %llu", &commit);
			sscanf(line, "dropped events: %llu", &dropped);
		}
		fclose(file);
		printf("COMPOSED_TRACE cpu=%d entries=%llu overrun=%llu commit_overrun=%llu dropped=%llu\n",
		       cpu, entries, overrun, commit, dropped);
		if (overrun || commit || dropped)
			return -1;
		*total += entries;
	}
	return 0;
}

static int traced_command(char *output, size_t capacity, uint64_t *entries)
{
	int length;
	if (write_text(TRACE "tracing_on", "0") ||
	    write_text(TRACE "current_tracer", "function") ||
	    write_text(TRACE "buffer_size_kb", "32768") ||
	    write_text(TRACE "trace", "\n") ||
	    write_text(TRACE "tracing_on", "1"))
		return -1;
	length = command_output(output, capacity);
	if (write_text(TRACE "tracing_on", "0") || length < 0 ||
	    trace_entries(entries))
		return -1;
	return length;
}

static int native_import_count(struct provider *item, uint64_t *count)
{
	struct bpf_map *map = bpf_object__find_map_by_name(item->object,
							"i_native_calls");
	uint32_t key = 0;

	*count = 0;
	return map && bpf_map_lookup_elem(bpf_map__fd(map), &key, count) ? -1 : 0;
}

static int publish_provider(int ctl, struct provider *item, unsigned index)
{
	struct ebpfos_ioc_admission_seal seal = {
		.prog_fd = -1, .map_fd = -1, .admission_fd = -1,
	};
	struct ebpfos_ioc_root_publish publish = {
		.version = 1, .expected_epoch = 0, .target_epoch = 1,
		.role_count = 1, .roles = {{ .role_type = ROLE }},
	};
	struct bpf_program *program;
	struct bpf_map *map;
	struct bpf_prog_info info = {};
	uint32_t map_ids[64] = {};
	uint32_t info_len = sizeof(info);
	int map_fds[64], map_count = 0;
	char path[128];
	size_t name_length = strnlen(item->name, sizeof(item->name));
	int rc;

	if (name_length == sizeof(item->name))
		return -1;
	snprintf(path, sizeof(path), "/opt/%.*s.o", (int)name_length,
		 item->name);
	item->object = bpf_object__open_file(path, NULL);
	if (libbpf_get_error(item->object)) {
		item->object = NULL;
		return -1;
	}
	bpf_object__for_each_map(map, item->object) {
		if (bpf_map__type(map) == (enum bpf_map_type)33 &&
		    !bpf_map__map_extra(map) &&
		    bpf_map__set_map_extra(map, 1ULL << 44))
			return -1;
	}
	program = bpf_object__next_program(item->object, NULL);
	if (!program || bpf_object__next_program(item->object, program))
		return -1;
	bpf_program__set_log_level(program, 2);
	bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
	if (bpf_program__set_flags(program, COMPONENT_FLAG))
		return -1;
	verifier_log[0] = 0;
	rc = bpf_object__load(item->object);
	if (rc) {
		size_t length = strnlen(verifier_log, sizeof(verifier_log));
		const char *tail = verifier_log + (length > 8192 ? length - 8192 : 0);

		printf("COMPOSED_REJECT symbol=%s rc=%d log_bytes=%zu\nVERIFIER_LOG_TAIL_BEGIN\n%s\nVERIFIER_LOG_TAIL_END\n",
		       item->name, rc, length, tail);
		return -1;
	}
	info.nr_map_ids = 64;
	info.map_ids = (uintptr_t)map_ids;
	if (bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &info_len) ||
	    info.nr_map_ids > 64) {
		printf("COMPOSED_STAGE symbol=%s step=prog_maps errno=%d count=%u\n",
		       item->name, errno, info.nr_map_ids);
		return -1;
	}
	for (map_count = 0; map_count < (int)info.nr_map_ids; map_count++) {
		map_fds[map_count] = bpf_map_get_fd_by_id(map_ids[map_count]);
		if (map_fds[map_count] < 0) {
			printf("COMPOSED_STAGE symbol=%s step=map_fd errno=%d id=%u\n",
			       item->name, errno, map_ids[map_count]);
			while (map_count)
				close(map_fds[--map_count]);
			return -1;
		}
	}
	seal.descriptor.abi_id = IRQ_ABI_ID;
	memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
	seal.descriptor.format_version = EBPFOS_ADMISSION_FORMAT_VERSION;
	seal.descriptor.header_size = sizeof(seal.descriptor);
	seal.descriptor.total_size = sizeof(seal.descriptor);
	seal.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
	seal.descriptor.use = 12;
	seal.descriptor.abi_version = 1;
	seal.descriptor.context_size = 12 * sizeof(uint64_t);
	seal.descriptor.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT;
	seal.prog_fd = bpf_program__fd(program);
	seal.map_count = map_count;
	seal.map_fds = (uintptr_t)map_fds;
	rc = ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &seal);
	while (map_count)
		close(map_fds[--map_count]);
	if (rc)
		printf("COMPOSED_STAGE symbol=%s step=seal errno=%d maps=%u\n",
		       item->name, errno, info.nr_map_ids);
	if (rc)
		return -1;
	item->admission_fd = seal.admission_fd;
	publish.object_id = OBJECT_BASE + index;
	publish.roles[0].admission_fd = item->admission_fd;
	if (ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &publish)) {
		printf("COMPOSED_STAGE symbol=%s step=publish errno=%d\n",
		       item->name, errno);
		return -1;
	}
	memcpy(item->route.symbol, item->name, name_length + 1);
	item->route.object_id = publish.object_id;
	item->route.role_type = ROLE;
	item->route.enable = 1;
	if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &item->route)) {
		printf("COMPOSED_STAGE symbol=%s step=route errno=%d\n",
		       item->name, errno);
		return -1;
	}
	item->active = 1;
	printf("COMPOSED_ENABLED symbol=%s\n", item->name);
	return 0;
}

int main(void)
{
	char native[256], compiled[256];
	uint64_t native_calls, traced_calls, component_calls = 0, fallbacks = 0;
	uint64_t native_import_calls = 0;
	int ctl, native_length, compiled_length, admitted = 0, exercised = 0;
	int mismatch = -1;
	size_t i;
	if (load_provider_names()) {
		puts("COMPOSED_FAIL provider manifest");
		return 1;
	}

	native_length = traced_command(native, sizeof(native), &native_calls);
	if (native_length < 0) {
		puts("COMPOSED_FAIL native command or trace");
		return 1;
	}
	printf("COMPOSED_NATIVE_OUTPUT_BEGIN\n%sCOMPOSED_NATIVE_OUTPUT_END\n", native);
	ctl = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (ctl < 0) {
		puts("COMPOSED_FAIL control");
		return 1;
	}
	for (i = 0; i < provider_count; i++) {
		if (publish_provider(ctl, &providers[i], i))
			printf("COMPOSED_UNAVAILABLE symbol=%s errno=%d\n",
			       providers[i].name, errno);
		else
			admitted++;
	}
	for (i = 0; i < provider_count; i++) {
		if (!providers[i].active)
			continue;
		if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &providers[i].route))
			goto fail;
		providers[i].before = providers[i].route.component_calls;
		providers[i].before_fallbacks = providers[i].route.native_fallbacks;
		if (native_import_count(&providers[i],
					&providers[i].before_native_imports))
			goto fail;
	}
	compiled_length = traced_command(compiled, sizeof(compiled), &traced_calls);
	if (compiled_length < 0)
		goto fail;
	printf("COMPOSED_COMPILED_OUTPUT_BEGIN\n%sCOMPOSED_COMPILED_OUTPUT_END\n", compiled);
	for (i = 0; i < provider_count; i++) {
		uint64_t delta, imports;
		if (!providers[i].active)
			continue;
		if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &providers[i].route))
			goto fail;
		if (native_import_count(&providers[i], &imports))
			goto fail;
		delta = providers[i].route.component_calls - providers[i].before;
		component_calls += delta;
		native_import_calls += imports - providers[i].before_native_imports;
		fallbacks += providers[i].route.native_fallbacks -
			providers[i].before_fallbacks;
		if (delta)
			exercised++;
		printf("COMPOSED_PROVIDER symbol=%s compiled_calls=%llu fallback=%llu native_imports=%llu provider=%u epoch=%llu\n",
		       providers[i].name, (unsigned long long)delta,
		       (unsigned long long)(providers[i].route.native_fallbacks -
			providers[i].before_fallbacks),
		       (unsigned long long)(imports - providers[i].before_native_imports),
		       providers[i].route.last_provider_id,
		       (unsigned long long)providers[i].route.last_epoch);
	}
	for (i = 0; i < provider_count; i++) {
		if (!providers[i].active)
			continue;
		providers[i].route.enable = 0;
		if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &providers[i].route))
			goto fail;
	}
	for (i = 0; i < (size_t)native_length && i < (size_t)compiled_length; i++)
		if (native[i] != compiled[i]) {
			mismatch = (int)i;
			break;
		}
	if (mismatch < 0 && native_length != compiled_length)
		mismatch = (int)i;
	printf("COMPOSED_RESULT selected=%zu substituted=%d exercised=%d compiled_calls=%llu fallbacks=%llu native_imports=%llu trace_calls=%llu native_trace_calls=%llu share=%.6f first_divergence=%d\n",
	       provider_count, admitted, exercised,
	       (unsigned long long)component_calls,
	       (unsigned long long)fallbacks,
	       (unsigned long long)native_import_calls,
	       (unsigned long long)traced_calls, (unsigned long long)native_calls,
	       traced_calls ? (double)component_calls / (double)traced_calls : 0.0,
	       mismatch);
	if (mismatch >= 0 || (size_t)admitted != provider_count || !component_calls) {
		puts("COMPOSED_FAIL divergence, incomplete admission, or no compiled calls");
		return 1;
	}
	puts("COMPOSED_DONE");
	return 0;
fail:
	printf("COMPOSED_FAIL route or workload errno=%d\n", errno);
	return 1;
}
