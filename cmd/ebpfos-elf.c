// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos-sha256.h"

#include <elf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/unistd.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#ifndef __NR_bpf
#error "bpf syscall number is unavailable"
#endif

#ifndef R_BPF_64_64
#define R_BPF_64_64 1
#endif
#ifndef R_BPF_64_32
#define R_BPF_64_32 10
#endif
#ifndef BPF_PSEUDO_KOP_CALL
#define BPF_PSEUDO_KOP_CALL 4
#endif
#ifndef BPF_PSEUDO_KOP_SIDECAR
#define BPF_PSEUDO_KOP_SIDECAR 3
#endif

#define EBPFOS_DEFAULT_VERIFIER_LOG_SIZE (1U << 20)
#define EBPFOS_PROVIDER_VERIFIER_LOG_SIZE (16U << 20)
#define EBPFOS_MAX_VERIFIER_LOG_SIZE (128U << 20)
#define EBPFOS_VERIFIER_LOG_ALIGN 4096U

int ebpfos_verifier_log_retry_size(uint32_t true_size, size_t current_size,
				    size_t *retry_size)
{
	uint64_t rounded;

	if (!retry_size) {
		errno = EINVAL;
		return -1;
	}
	*retry_size = 0;
	if (current_size > EBPFOS_MAX_VERIFIER_LOG_SIZE ||
	    true_size <= current_size) {
		errno = EINVAL;
		return -1;
	}
	rounded = ((uint64_t)true_size + EBPFOS_VERIFIER_LOG_ALIGN - 1U) &
		  ~(uint64_t)(EBPFOS_VERIFIER_LOG_ALIGN - 1U);
	if (rounded < true_size || rounded > EBPFOS_MAX_VERIFIER_LOG_SIZE ||
	    rounded > UINT32_MAX) {
		errno = E2BIG;
		return -1;
	}
	*retry_size = (size_t)rounded;
	return 0;
}

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

int ebpfos_create_array_map(uint32_t key_size, uint32_t value_size,
			    uint32_t max_entries, uint32_t map_flags)
{
	union bpf_attr attr = {
		.map_type = BPF_MAP_TYPE_ARRAY,
		.key_size = key_size,
		.value_size = value_size,
		.max_entries = max_entries,
		.map_flags = map_flags,
	};

	if (!key_size || !value_size || !max_entries) {
		errno = EINVAL;
		return -1;
	}
	return bpf_syscall(BPF_MAP_CREATE, &attr);
}

int ebpfos_map_freeze(int map_fd)
{
	union bpf_attr attr = { .map_fd = (uint32_t)map_fd };

	if (map_fd < 0) {
		errno = EINVAL;
		return -1;
	}
	return bpf_syscall(BPF_MAP_FREEZE, &attr);
}

int ebpfos_map_lookup(int map_fd, const void *key, void *value)
{
	union bpf_attr attr = {
		.map_fd = (uint32_t)map_fd,
		.key = (uint64_t)(uintptr_t)key,
		.value = (uint64_t)(uintptr_t)value,
	};

	if (map_fd < 0 || !key || !value) {
		errno = EINVAL;
		return -1;
	}
	return bpf_syscall(BPF_MAP_LOOKUP_ELEM, &attr);
}

int ebpfos_map_update(int map_fd, const void *key, const void *value,
			      uint64_t flags)
{
	union bpf_attr attr = {
		.map_fd = (uint32_t)map_fd,
		.key = (uint64_t)(uintptr_t)key,
		.value = (uint64_t)(uintptr_t)value,
		.flags = flags,
	};

	if (map_fd < 0 || !key || !value) {
		errno = EINVAL;
		return -1;
	}
	return bpf_syscall(BPF_MAP_UPDATE_ELEM, &attr);
}

static void *read_file_snapshot(const char *path, size_t *size_out)
{
	struct stat stat_buffer;
	unsigned char *data = NULL;
	size_t offset = 0;
	size_t size;
	int fd = open(path, O_RDONLY | O_CLOEXEC);

	if (fd < 0)
		return NULL;
	if (fstat(fd, &stat_buffer))
		goto out_error;
	if (!S_ISREG(stat_buffer.st_mode) || stat_buffer.st_size <= 0 ||
	    (uintmax_t)stat_buffer.st_size > SIZE_MAX) {
		errno = EINVAL;
		goto out_error;
	}
	size = (size_t)stat_buffer.st_size;
	data = malloc(size);
	if (!data)
		goto out_error;
	while (offset < size) {
		ssize_t count = read(fd, data + offset, size - offset);

		if (count < 0) {
			if (errno == EINTR)
				continue;
			goto out_error;
		}
		if (!count) {
			errno = EIO;
			goto out_error;
		}
		offset += (size_t)count;
	}
	close(fd);
	*size_out = size;
	return data;

out_error:
	{
		int saved_errno = errno;

		free(data);
		close(fd);
		errno = saved_errno;
	}
	return NULL;
}

static const Elf64_Shdr *elf_sections(const void *data, size_t size,
				      const Elf64_Ehdr **header_out)
{
	const Elf64_Ehdr *header = data;
	const Elf64_Shdr *sections;

	if (size < sizeof(*header) ||
	    memcmp(header->e_ident, ELFMAG, SELFMAG) ||
	    header->e_ident[EI_CLASS] != ELFCLASS64 ||
	    header->e_machine != EM_BPF ||
	    header->e_shentsize != sizeof(Elf64_Shdr) || !header->e_shnum ||
	    header->e_shstrndx >= header->e_shnum)
		return NULL;
	if (header->e_shoff > size ||
	    (uint64_t)header->e_shnum * sizeof(*sections) > size - header->e_shoff)
		return NULL;
	sections = (const Elf64_Shdr *)((const char *)data + header->e_shoff);
	if (sections[header->e_shstrndx].sh_offset > size ||
	    sections[header->e_shstrndx].sh_size >
		size - sections[header->e_shstrndx].sh_offset)
		return NULL;
	*header_out = header;
	return sections;
}

static const Elf64_Shdr *find_section(const void *data, size_t size,
				      const char *wanted,
				      unsigned int *index_out)
{
	const Elf64_Ehdr *header;
	const Elf64_Shdr *sections = elf_sections(data, size, &header);
	const char *names;
	unsigned int i;

	if (!sections)
		return NULL;
	names = (const char *)data + sections[header->e_shstrndx].sh_offset;

	for (i = 0; i < header->e_shnum; i++) {
		const char *name;
		size_t remaining;

		if (sections[i].sh_name >= sections[header->e_shstrndx].sh_size)
			continue;
		name = names + sections[i].sh_name;
		remaining = sections[header->e_shstrndx].sh_size -
			    sections[i].sh_name;
		if (!memchr(name, '\0', remaining) || strcmp(name, wanted))
			continue;
		if (sections[i].sh_offset > size ||
		    sections[i].sh_size > size - sections[i].sh_offset)
			return NULL;
		if (index_out)
			*index_out = i;
		return &sections[i];
	}
	return NULL;
}

static int patch_relocations(const void *data, size_t size,
			     const Elf64_Ehdr *header,
			     const Elf64_Shdr *sections,
			     unsigned int program_index,
			     struct bpf_insn *instructions,
			     size_t instruction_count,
			     const struct ebpfos_program_load_opts *opts)
{
	unsigned int i;
	unsigned int map_patched = 0;
	unsigned int kfunc_patched = 0;
	uint64_t kfunc_seen = 0;
	uint64_t kfunc_required;

	if (opts->kfunc_count > 64)
		return -1;
	kfunc_required = opts->kfunc_count == 64 ? UINT64_MAX :
		((1ULL << opts->kfunc_count) - 1);

	for (i = 0; i < header->e_shnum; i++) {
		const Elf64_Shdr *relocations = &sections[i];
		const Elf64_Shdr *symbols;
		const Elf64_Shdr *strings;
		const Elf64_Sym *symbol_table;
		const char *string_table;
		size_t relocation_count;
		size_t symbol_count;
		size_t j;

		if (relocations->sh_info != program_index ||
		    (relocations->sh_type != SHT_REL &&
		     relocations->sh_type != SHT_RELA))
			continue;
		if (relocations->sh_type != SHT_REL)
			return -1;
		if (relocations->sh_link >= header->e_shnum ||
		    relocations->sh_entsize != sizeof(Elf64_Rel) ||
		    relocations->sh_offset > size ||
		    relocations->sh_size > size - relocations->sh_offset ||
		    relocations->sh_size % sizeof(Elf64_Rel))
			return -1;
		symbols = &sections[relocations->sh_link];
		if (symbols->sh_type != SHT_SYMTAB ||
		    symbols->sh_link >= header->e_shnum ||
		    symbols->sh_entsize != sizeof(Elf64_Sym) ||
		    symbols->sh_offset > size ||
		    symbols->sh_size > size - symbols->sh_offset ||
		    symbols->sh_size % sizeof(Elf64_Sym))
			return -1;
		strings = &sections[symbols->sh_link];
		if (strings->sh_type != SHT_STRTAB || strings->sh_offset > size ||
		    strings->sh_size > size - strings->sh_offset)
			return -1;

		symbol_table = (const Elf64_Sym *)((const char *)data +
						     symbols->sh_offset);
		string_table = (const char *)data + strings->sh_offset;
		symbol_count = symbols->sh_size / sizeof(*symbol_table);
		relocation_count = relocations->sh_size / sizeof(Elf64_Rel);
		for (j = 0; j < relocation_count; j++) {
			const Elf64_Rel *relocation =
				(const Elf64_Rel *)((const char *)data +
					relocations->sh_offset) + j;
			unsigned int symbol_index = ELF64_R_SYM(relocation->r_info);
			unsigned int type = ELF64_R_TYPE(relocation->r_info);
			const char *name;
			size_t name_remaining;
			size_t instruction_index;
			size_t kfunc_index;

			if (symbol_index >= symbol_count ||
			    relocation->r_offset % sizeof(struct bpf_insn))
				return -1;
			if (symbol_table[symbol_index].st_name >= strings->sh_size)
				return -1;
			name = string_table + symbol_table[symbol_index].st_name;
			name_remaining = strings->sh_size -
					 symbol_table[symbol_index].st_name;
			if (!memchr(name, '\0', name_remaining))
				return -1;
			instruction_index = relocation->r_offset /
					    sizeof(struct bpf_insn);
			if (type == R_BPF_64_64 && opts->map_symbol &&
			    opts->map_fd >= 0 && !strcmp(name, opts->map_symbol)) {
				if (ELF64_ST_TYPE(symbol_table[symbol_index].st_info) !=
					STT_OBJECT ||
				    symbol_table[symbol_index].st_shndx == SHN_UNDEF ||
				    symbol_table[symbol_index].st_shndx >= header->e_shnum ||
				    instruction_index + 1 >= instruction_count ||
			    instructions[instruction_index].code !=
				(BPF_LD | BPF_DW | BPF_IMM) ||
			    instructions[instruction_index].src_reg != 0 ||
			    instructions[instruction_index].off != 0 ||
			    instructions[instruction_index + 1].code != 0 ||
			    instructions[instruction_index + 1].dst_reg != 0 ||
			    instructions[instruction_index + 1].src_reg != 0 ||
			    instructions[instruction_index + 1].off != 0 ||
			    instructions[instruction_index + 1].imm != 0)
					return -1;
				instructions[instruction_index].src_reg = BPF_PSEUDO_MAP_FD;
				instructions[instruction_index].imm = opts->map_fd;
				instructions[instruction_index + 1].imm = 0;
				map_patched++;
			} else if (type == R_BPF_64_32 && opts->kfuncs &&
				   opts->kfunc_count) {
				for (kfunc_index = 0; kfunc_index < opts->kfunc_count;
				     kfunc_index++)
					if (opts->kfuncs[kfunc_index].symbol &&
					    opts->kfuncs[kfunc_index].btf_id &&
					    !strcmp(name,
						    opts->kfuncs[kfunc_index].symbol))
						break;
				if (kfunc_index == opts->kfunc_count)
					return -1;
				if (opts->kfuncs[kfunc_index].call_type !=
						EBPFOS_BPF_RELOC_KFUNC &&
				    opts->kfuncs[kfunc_index].call_type !=
						EBPFOS_BPF_RELOC_KOP)
					return -1;
				if (symbol_table[symbol_index].st_shndx != SHN_UNDEF ||
				    instruction_index >= instruction_count ||
				    instructions[instruction_index].code !=
					(BPF_JMP | BPF_CALL) ||
				    instructions[instruction_index].src_reg !=
					BPF_PSEUDO_CALL ||
				    instructions[instruction_index].off ||
				    instructions[instruction_index].imm != -1)
					return -1;
				if (opts->kfuncs[kfunc_index].call_type ==
				    EBPFOS_BPF_RELOC_KOP) {
					if (!instruction_index ||
					    instructions[instruction_index - 1].code !=
						(BPF_ALU64 | BPF_MOV | BPF_K) ||
					    instructions[instruction_index - 1].src_reg !=
						BPF_PSEUDO_KOP_SIDECAR)
						return -1;
					instructions[instruction_index].src_reg =
						BPF_PSEUDO_KOP_CALL;
				} else {
					instructions[instruction_index].src_reg =
						BPF_PSEUDO_KFUNC_CALL;
				}
				instructions[instruction_index].imm =
					opts->kfuncs[kfunc_index].btf_id;
				kfunc_patched++;
				kfunc_seen |= 1ULL << kfunc_index;
			} else {
				return -1;
			}
		}
	}
	return (opts->map_symbol ? !map_patched : map_patched) ||
	       (opts->kfunc_count ? !kfunc_patched ||
				      kfunc_seen != kfunc_required :
				     kfunc_patched) ? -1 : 0;
}

int ebpfos_measure_load_image(const void *image, size_t instruction_count,
			      uint8_t digest[32])
{
	const struct bpf_insn *instructions = image;
	struct ebpfos_sha256 hash;
	struct bpf_insn instruction;
	bool map_second = false;
	size_t index;

	if (!instructions || !instruction_count || !digest) {
		errno = EINVAL;
		return -1;
	}
	ebpfos_sha256_init(&hash);
	for (index = 0; index < instruction_count; index++) {
		instruction = instructions[index];
		if (!map_second && instruction.code == (BPF_LD | BPF_DW | BPF_IMM) &&
		    (instruction.src_reg == BPF_PSEUDO_MAP_FD ||
		     instruction.src_reg == BPF_PSEUDO_MAP_VALUE)) {
			instruction.imm = 0;
			map_second = true;
		} else if (map_second && instruction.code == 0 &&
			   instruction.dst_reg == 0 && instruction.src_reg == 0 &&
			   instruction.off == 0) {
			instruction.imm = 0;
			map_second = false;
		} else {
			map_second = false;
		}
		ebpfos_sha256_update(&hash, &instruction, sizeof(instruction));
	}
	ebpfos_sha256_final(&hash, digest);
	return 0;
}

static void record_verifier_diagnostic(
	struct ebpfos_verifier_diagnostic *diagnostic, const char *log,
	size_t log_capacity, uint32_t kernel_log_true_size, int load_errno,
	bool kernel_log_truncated)
{
	size_t available = log ? strnlen(log, log_capacity) : 0;
	size_t copied = 0;

	if (!diagnostic)
		return;
	diagnostic->load_errno = load_errno;
	diagnostic->kernel_log_true_size = kernel_log_true_size;
	diagnostic->kernel_log_truncated = kernel_log_truncated;
	diagnostic->capture_truncated = 0;
	diagnostic->log_size = available;
	if (diagnostic->log && diagnostic->log_capacity) {
		copied = available;
		if (copied >= diagnostic->log_capacity)
			copied = diagnostic->log_capacity - 1;
		if (copied)
			memcpy(diagnostic->log, log, copied);
		diagnostic->log[copied] = '\0';
	}
	if (available > copied)
		diagnostic->capture_truncated = 1;
}

int ebpfos_load_program_snapshot(const void *data, size_t size,
				 const char *source, const char *section,
				 const struct ebpfos_program_load_opts *opts)
{
	static const char license[] = "GPL";
	const Elf64_Ehdr *header;
	const Elf64_Shdr *sections;
	const Elf64_Shdr *program;
	union bpf_attr attr = { 0 };
	struct bpf_insn *instructions = NULL;
	char *log = NULL;
	size_t log_size = 0;
	size_t instruction_count;
	unsigned int program_index;
	bool log_truncated = false;
	int fd = -1;
	int load_errno = 0;

	if (opts && opts->diagnostic) {
		opts->diagnostic->log_size = 0;
		opts->diagnostic->kernel_log_true_size = 0;
		opts->diagnostic->load_errno = 0;
		opts->diagnostic->kernel_log_truncated = 0;
		opts->diagnostic->capture_truncated = 0;
		if (opts->diagnostic->log && opts->diagnostic->log_capacity)
			opts->diagnostic->log[0] = '\0';
	}
	if (!data || !size || !source || !section || !opts) {
		errno = EINVAL;
		return -1;
	}
	sections = elf_sections(data, size, &header);
	program = find_section(data, size, section, &program_index);
	if (!program || !program->sh_size ||
	    program->sh_size % sizeof(struct bpf_insn)) {
		errno = ENOEXEC;
		fprintf(stderr, "%s: invalid or missing section %s\n", source,
			section);
		goto out;
	}
	instruction_count = program->sh_size / sizeof(struct bpf_insn);
	instructions = malloc(program->sh_size);
	if (!instructions)
		goto out;
	memcpy(instructions, (const char *)data + program->sh_offset,
	       program->sh_size);
	if (!sections || patch_relocations(data, size, header, sections,
					       program_index, instructions,
					       instruction_count, opts)) {
		errno = ENOEXEC;
		fprintf(stderr, "%s: unsupported relocation in section %s\n",
			source, section);
		goto out;
	}
	if (opts->load_image_sha256)
		ebpfos_measure_load_image(instructions, instruction_count,
					  opts->load_image_sha256);
	if (opts->exact_insn_count)
		*opts->exact_insn_count = (uint32_t)instruction_count;

	log_size = opts->prog_flags &
		(EBPFOS_BPF_F_PROVIDER | EBPFOS_BPF_F_META) ?
		EBPFOS_PROVIDER_VERIFIER_LOG_SIZE :
		EBPFOS_DEFAULT_VERIFIER_LOG_SIZE;
	log = calloc(1, log_size);
	if (!log)
		goto out;
	attr.prog_type = opts->prog_type;
	attr.prog_flags = opts->prog_flags;
	attr.insn_cnt = (uint32_t)instruction_count;
	attr.insns = (uint64_t)(uintptr_t)instructions;
	attr.license = (uint64_t)(uintptr_t)license;
	attr.log_buf = (uint64_t)(uintptr_t)log;
	attr.log_size = (uint32_t)log_size;
	attr.log_level = 1;
	fd = bpf_syscall(BPF_PROG_LOAD, &attr);
	load_errno = fd < 0 ? errno : 0;
	if (fd < 0 && load_errno == ENOSPC) {
		size_t next_size;

		if (!ebpfos_verifier_log_retry_size(attr.log_true_size, log_size,
						    &next_size)) {
			char *next_log = calloc(1, next_size);

			if (!next_log) {
				load_errno = errno;
			} else {
				free(log);
				log = next_log;
				log_size = next_size;
				attr.log_buf = (uint64_t)(uintptr_t)log;
				attr.log_size = (uint32_t)log_size;
				attr.log_true_size = 0;
				fd = bpf_syscall(BPF_PROG_LOAD, &attr);
				load_errno = fd < 0 ? errno : 0;
			}
		} else {
			/* Preserve the kernel's truncation errno, not helper errno. */
			load_errno = ENOSPC;
		}
	}
	if (fd < 0) {
		log_truncated = load_errno == ENOSPC;
		fprintf(stderr,
			"BPF_PROG_LOAD %s/%s: %s (log=%zu true=%u verifier_log=%s)\n%s\n",
			source, section, strerror(load_errno), log_size,
			attr.log_true_size,
			log_truncated ? "TRUNCATED" : "COMPLETE", log);
		errno = load_errno;
	}
out:
	if (fd < 0 && !load_errno)
		load_errno = errno ? errno : EIO;
	record_verifier_diagnostic(opts ? opts->diagnostic : NULL, log, log_size,
				   attr.log_true_size, load_errno,
				   fd < 0 && load_errno == ENOSPC);
	free(instructions);
	free(log);
	if (fd < 0 && load_errno)
		errno = load_errno;
	return fd;
}

int ebpfos_load_program(const char *path, const char *section,
			const struct ebpfos_program_load_opts *opts)
{
	void *data;
	size_t size = 0;
	int fd;

	if (!path || !section || !opts) {
		errno = EINVAL;
		return -1;
	}
	data = read_file_snapshot(path, &size);
	if (!data) {
		perror(path);
		return -1;
	}
	fd = ebpfos_load_program_snapshot(data, size, path, section, opts);
	free(data);
	return fd;
}

typedef int (*ebpfos_snapshot_loader_fn)(
	const void *data, size_t size, const char *source, const char *section,
	const struct ebpfos_program_load_opts *opts);

void ebpfos_discard_prepared_program_set(
	struct ebpfos_prepared_program_set *prepared)
{
	size_t index;

	if (!prepared)
		return;
	if (prepared->fds) {
		for (index = 0; index < prepared->count; index++) {
			if (prepared->fds[index] >= 0)
				close(prepared->fds[index]);
		}
	}
	free(prepared->fds);
	prepared->fds = NULL;
	prepared->count = 0;
	prepared->failed_member = SIZE_MAX;
	prepared->prepare_errno = 0;
	prepared->admission_stage = EBPFOS_PACKAGE_ADMISSION_NONE;
	prepared->admission_errno = 0;
}

static int prepare_program_set_with_loader(
	const void *data, size_t size, const char *source,
	const struct ebpfos_program_member *members, size_t member_count,
	struct ebpfos_prepared_program_set *prepared,
	ebpfos_snapshot_loader_fn loader)
{
	size_t index;
	int saved_errno;

	if (prepared && !prepared->fds && !prepared->count) {
		prepared->failed_member = SIZE_MAX;
		prepared->prepare_errno = 0;
		prepared->admission_stage = EBPFOS_PACKAGE_ADMISSION_NONE;
		prepared->admission_errno = 0;
	}
	if (!data || !size || !source || !members || !member_count || !prepared ||
	    prepared->fds || prepared->count || !loader) {
		errno = EINVAL;
		if (prepared && !prepared->fds && !prepared->count)
			prepared->prepare_errno = errno;
		return -1;
	}
	if (member_count > SIZE_MAX / sizeof(*prepared->fds)) {
		errno = EOVERFLOW;
		prepared->prepare_errno = errno;
		return -1;
	}
	prepared->fds = malloc(member_count * sizeof(*prepared->fds));
	if (!prepared->fds) {
		prepared->prepare_errno = errno;
		return -1;
	}
	prepared->count = 0;
	for (index = 0; index < member_count; index++) {
		if (!members[index].section || !members[index].opts) {
			errno = EINVAL;
			goto rollback;
		}
		prepared->fds[index] = loader(data, size, source,
					      members[index].section,
					      members[index].opts);
		if (prepared->fds[index] < 0)
			goto rollback;
		prepared->count++;
	}
	return 0;

rollback:
	saved_errno = errno;
	ebpfos_discard_prepared_program_set(prepared);
	prepared->failed_member = index;
	prepared->prepare_errno = saved_errno;
	errno = saved_errno;
	return -1;
}

int ebpfos_prepare_program_set_snapshot(
	const void *data, size_t size, const char *source,
	const struct ebpfos_program_member *members, size_t member_count,
	struct ebpfos_prepared_program_set *prepared)
{
	return prepare_program_set_with_loader(data, size, source, members,
					      member_count, prepared,
					      ebpfos_load_program_snapshot);
}

int ebpfos_prepare_program_set(
	const char *path, const struct ebpfos_program_member *members,
	size_t member_count, struct ebpfos_prepared_program_set *prepared)
{
	void *data;
	size_t size = 0;
	int result;

	if (!path) {
		errno = EINVAL;
		return -1;
	}
	data = read_file_snapshot(path, &size);
	if (!data) {
		perror(path);
		return -1;
	}
	result = ebpfos_prepare_program_set_snapshot(data, size, path, members,
						     member_count, prepared);
	free(data);
	return result;
}

int ebpfos_admit_and_publish_program_set(
	struct ebpfos_prepared_program_set *prepared,
	uint64_t expected_epoch, uint64_t target_epoch,
	const struct ebpfos_package_admission_ops *ops)
{
	ebpfos_package_admission_check_fn checks[4];
	size_t index;
	int saved_errno;
	enum ebpfos_package_admission_stage failed_stage;
	static const enum ebpfos_package_admission_stage check_stages[] = {
		EBPFOS_PACKAGE_ADMISSION_CONTRACT,
		EBPFOS_PACKAGE_ADMISSION_CAPABILITIES,
		EBPFOS_PACKAGE_ADMISSION_STATE_SCHEMA,
		EBPFOS_PACKAGE_ADMISSION_MIGRATION,
	};

	if (prepared) {
		prepared->admission_stage = EBPFOS_PACKAGE_ADMISSION_NONE;
		prepared->admission_errno = 0;
	}

	if (!prepared || !prepared->fds || !prepared->count || !ops ||
	    !ops->check_contract || !ops->check_capabilities ||
	    !ops->check_state_schema || !ops->check_migration ||
	    !ops->publish_epoch || expected_epoch == UINT64_MAX ||
	    target_epoch != expected_epoch + 1) {
		saved_errno = EINVAL;
		if (prepared && prepared->fds && prepared->count)
			ebpfos_discard_prepared_program_set(prepared);
		if (prepared)
			prepared->admission_errno = saved_errno;
		errno = saved_errno;
		return -1;
	}
	checks[0] = ops->check_contract;
	checks[1] = ops->check_capabilities;
	checks[2] = ops->check_state_schema;
	checks[3] = ops->check_migration;
	for (index = 0; index < sizeof(checks) / sizeof(checks[0]); index++) {
		if (!checks[index](prepared, ops->context))
			continue;
		saved_errno = errno ? errno : EACCES;
		failed_stage = check_stages[index];
		goto rollback;
	}
	if (ops->publish_epoch(prepared, expected_epoch, target_epoch,
			       ops->context)) {
		saved_errno = errno ? errno : EIO;
		failed_stage = EBPFOS_PACKAGE_ADMISSION_PUBLICATION;
		goto rollback;
	}
	prepared->admission_stage = EBPFOS_PACKAGE_ADMISSION_COMPLETE;
	return 0;

rollback:
	ebpfos_discard_prepared_program_set(prepared);
	prepared->admission_stage = failed_stage;
	prepared->admission_errno = saved_errno;
	errno = saved_errno;
	return -1;
}

int ebpfos_load_component_program(const char *path, const char *section)
{
	const struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT,
		.map_fd = -1,
	};

	return ebpfos_load_program(path, section, &opts);
}
