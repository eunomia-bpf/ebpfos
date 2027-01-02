/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef EBPFOS_AOT_EXPORT_H
#define EBPFOS_AOT_EXPORT_H
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <linux/bpf.h>
#include <bpf/btf.h>
#include <linux/bpf_aot.h>

static int aot_prog_info(int fd, struct bpf_prog_info *record)
{
	union bpf_attr attr = {};

	attr.info.bpf_fd = fd;
	attr.info.info_len = sizeof(*record);
	attr.info.info = (uintptr_t)record;
	return syscall(__NR_bpf, BPF_OBJ_GET_INFO_BY_FD, &attr, sizeof(attr));
}

/* Retain backend inputs for real export failures. This is build-tool output,
 * never an interpreter or an additional check in a translated function. */
static void aot_dump_export_failure(int fd, const char *program, const char *directory,
				    const struct bpf_func_info *functions, uint32_t count,
				    const struct btf *types)
{
	struct bpf_prog_info info = {};
	void *insns;
	char path[2048];
	FILE *out;
	uint32_t bytes;
	const void *btf;

	if (aot_prog_info(fd, &info) || !info.xlated_prog_len)
		return;
	bytes = info.xlated_prog_len;
	insns = malloc(bytes);
	if (!insns)
		return;
	memset(&info, 0, sizeof(info));
	info.xlated_prog_len = bytes;
	info.xlated_prog_insns = (uintptr_t)insns;
	if (!aot_prog_info(fd, &info)) {
		snprintf(path, sizeof(path), "%s/%s.xlated", directory, program);
		out = fopen(path, "wb");
		if (out) { fwrite(insns, info.xlated_prog_len < bytes ? info.xlated_prog_len : bytes, 1, out); fclose(out); }
	}
	free(insns);
	if (functions && count) {
		snprintf(path, sizeof(path), "%s/%s.funcinfo", directory, program);
		out = fopen(path, "wb");
		if (out) { fwrite(functions, sizeof(*functions), count, out); fclose(out); }
	}
	btf = types ? btf__raw_data(types, &bytes) : NULL;
	if (btf) {
		snprintf(path, sizeof(path), "%s/%s.btf", directory, program);
		out = fopen(path, "wb");
		if (out) { fwrite(btf, bytes, 1, out); fclose(out); }
	}
}
/* Dump the rewritten BPF instruction stream the JIT consumed. Its branch and
 * call offsets are instruction-relative, so two loads of one definition
 * produce the same bytes unless a verifier pass rewrote something. */
static inline int aot_dump_xlated(int fd, const char *program, const char *directory)
{
	struct bpf_prog_info info = {};
	void *insns;
	FILE *out;
	char path[2048];
	uint32_t bytes;

	if (aot_prog_info(fd, &info) || !info.xlated_prog_len) return 0;
	bytes = info.xlated_prog_len;
	insns = malloc(bytes);
	if (!insns) return -ENOMEM;
	memset(&info, 0, sizeof(info));
	info.xlated_prog_len = bytes;
	info.xlated_prog_insns = (uintptr_t)insns;
	if (aot_prog_info(fd, &info)) { free(insns); return -errno; }
	snprintf(path, sizeof(path), "%s/%s.xlated", directory, program);
	out = fopen(path, "wb");
	if (!out) { free(insns); return -errno; }
	if (fwrite(insns, info.xlated_prog_len, 1, out) != 1) { int error = -EIO; fclose(out); free(insns); return error; }
	fclose(out);
	free(insns);
	return 0;
}


/* Dump this program's JIT image, byte for byte, as one file per program name.
 * Two loads of the same compiled definition can then be compared with cmp, so
 * whether a load flag changes the emitted machine code needs no digest of our
 * own. */
static inline int aot_dump_jited(int fd, const char *program, const char *directory)
{
	struct bpf_prog_info info = {};
	void *image;
	FILE *out;
	char path[2048];
	uint32_t bytes;

	if (aot_prog_info(fd, &info) || !info.jited_prog_len) return 0;
	bytes = info.jited_prog_len;
	image = malloc(bytes);
	if (!image) return -ENOMEM;
	memset(&info, 0, sizeof(info));
	info.jited_prog_len = bytes;
	info.jited_prog_insns = (uintptr_t)image;
	if (aot_prog_info(fd, &info)) { free(image); return -errno; }
	snprintf(path, sizeof(path), "%s/%s.jited", directory, program);
	out = fopen(path, "wb");
	if (!out) { free(image); return -errno; }
	if (fwrite(image, info.jited_prog_len, 1, out) != 1) { int error = -EIO; fclose(out); free(image); return error; }
	fclose(out);
	free(image);
	return 0;
}

static inline int aot_export_fd(int fd, const char *program, const char *directory, FILE *records)
{
	struct bpf_prog_info record = {};
	uint32_t count, i, tier;
	struct bpf_func_info *functions = NULL;
	struct btf *types = NULL;
	uint32_t nfunctions, btf_id;
	int result = 0;
	bool dumped = false;

	if (aot_prog_info(fd, &record)) return -errno;
	tier = record.tier;
	count = record.nr_jited_ksyms;
	nfunctions = record.nr_func_info;
	btf_id = record.btf_id;
	if (nfunctions && btf_id) {
		functions = (struct bpf_func_info *)calloc(nfunctions, sizeof(*functions));
		if (!functions) return -ENOMEM;
		memset(&record, 0, sizeof(record));
		record.nr_func_info = nfunctions;
		record.func_info = (uintptr_t)functions;
		record.func_info_rec_size = sizeof(*functions);
		if (aot_prog_info(fd, &record)) { free(functions); return -errno; }
		types = btf__load_from_kernel_by_id(btf_id);
		if (libbpf_get_error(types)) types = NULL;
	}
	for (i = 0; i < count; i++) {
		struct bpf_aot_request request = { .func_index = i };
		if (getenv("AOTJIT_PATCHABLE_JUMPS")) request.flags |= BPF_AOT_F_PATCHABLE_JUMPS;
		void *data = NULL;
		FILE *out;
		char filename[512], path[2048];
		int err;
		bool jit_error = false;
		const char *function = "";
		if (types && i < nfunctions) {
			const struct btf_type *type = btf__type_by_id(types, functions[i].type_id);
			if (type) function = btf__name_by_offset(types, type->name_off);
		}

		memset(&record, 0, sizeof(record));
		record.aot_request = (uintptr_t)&request;
		err = aot_prog_info(fd, &record) ? errno : 0;
		jit_error = err == EOPNOTSUPP;
		if (!err) {
			uint32_t size = record.aot_size;
			data = malloc(size);
			if (!data) { err = ENOMEM; goto row; }
			/* Info outputs are also input capacities. Do not accidentally
			 * request translated/JIT bytes through the returned lengths.
			 */
			memset(&record, 0, sizeof(record));
			record.aot_request = (uintptr_t)&request;
			record.aot_size = size;
			record.aot_elf = (uintptr_t)data;
			if (aot_prog_info(fd, &record)) {
				err = errno; jit_error = err == EOPNOTSUPP; goto row;
			}
			snprintf(filename, sizeof(filename), "%s-%u.o", program, i);
			snprintf(path, sizeof(path), "%s/%s", directory, filename);
			out = fopen(path, "wb");
			if (!out) { err = errno; goto row; }
			if (fwrite(data, record.aot_size, 1, out) != 1) err = EIO;
			fclose(out);
		}
row:
		if (err && !dumped) {
			aot_dump_export_failure(fd, program, directory, functions, nfunctions, types);
			dumped = true;
		}
		fprintf(records, "%s,%u,%s,%u,%d,%s,%u,%u\n", program, i, function,
			err ? tier : record.tier, err, err ? "" : filename,
			err ? 0 : record.aot_size, jit_error);
		fflush(records);
		free(data);
		if (err && !jit_error) result = -err;
	}
	btf__free(types);
	free(functions);
	return result;
}
#endif
