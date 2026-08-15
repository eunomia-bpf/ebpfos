// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"

#include <elf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#ifndef __NR_bpf
#error "bpf syscall number is unavailable"
#endif

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static void *map_file(const char *path, size_t *size_out)
{
	struct stat stat_buffer;
	void *data;
	int fd = open(path, O_RDONLY | O_CLOEXEC);

	if (fd < 0)
		return MAP_FAILED;
	if (fstat(fd, &stat_buffer) || stat_buffer.st_size <= 0) {
		close(fd);
		errno = EINVAL;
		return MAP_FAILED;
	}
	data = mmap(NULL, (size_t)stat_buffer.st_size, PROT_READ, MAP_PRIVATE,
		    fd, 0);
	close(fd);
	if (data != MAP_FAILED)
		*size_out = (size_t)stat_buffer.st_size;
	return data;
}

static const Elf64_Shdr *find_section(const void *data, size_t size,
				      const char *wanted)
{
	const Elf64_Ehdr *header = data;
	const Elf64_Shdr *sections;
	const char *names;
	unsigned int i;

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
	names = (const char *)data + sections[header->e_shstrndx].sh_offset;

	for (i = 0; i < header->e_shnum; i++) {
		const char *name;

		if (sections[i].sh_name >= sections[header->e_shstrndx].sh_size)
			continue;
		name = names + sections[i].sh_name;
		if (strcmp(name, wanted))
			continue;
		if (sections[i].sh_offset > size ||
		    sections[i].sh_size > size - sections[i].sh_offset)
			return NULL;
		return &sections[i];
	}
	return NULL;
}

int ebpfos_load_raw_program(const char *path, const char *section)
{
	static const char license[] = "GPL";
	const Elf64_Shdr *program;
	union bpf_attr attr = { 0 };
	void *data = MAP_FAILED;
	char *log = NULL;
	size_t size = 0;
	int fd = -1;

	data = map_file(path, &size);
	if (data == MAP_FAILED) {
		perror(path);
		return -1;
	}
	program = find_section(data, size, section);
	if (!program || !program->sh_size ||
	    program->sh_size % sizeof(struct bpf_insn)) {
		errno = ENOEXEC;
		fprintf(stderr, "%s: invalid or missing section %s\n", path, section);
		goto out;
	}

	log = calloc(1, 1U << 20);
	if (!log)
		goto out;
	attr.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT;
	attr.insn_cnt = (uint32_t)(program->sh_size / sizeof(struct bpf_insn));
	attr.insns = (uint64_t)(uintptr_t)((const char *)data +
					     program->sh_offset);
	attr.license = (uint64_t)(uintptr_t)license;
	attr.log_buf = (uint64_t)(uintptr_t)log;
	attr.log_size = 1U << 20;
	attr.log_level = 1;
	fd = bpf_syscall(BPF_PROG_LOAD, &attr);
	if (fd < 0)
		fprintf(stderr, "BPF_PROG_LOAD %s/%s: %s\n%s\n", path,
			section, strerror(errno), log);
out:
	free(log);
	munmap(data, size);
	return fd;
}
