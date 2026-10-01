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
#define EBPFOS_CONTINUATION_MANIFEST_BYTES 12336U
#define EBPFOS_CONTINUATION_HEADER_BYTES 48U
#define EBPFOS_CONTINUATION_EDGE_BYTES 192U
#define EBPFOS_CONTINUATION_EDGE_MAX 64U

static uint32_t load_le32(const uint8_t *value)
{
	return (uint32_t)value[0] | (uint32_t)value[1] << 8 |
	       (uint32_t)value[2] << 16 | (uint32_t)value[3] << 24;
}

static uint64_t load_le64(const uint8_t *value)
{
	return (uint64_t)load_le32(value) |
	       (uint64_t)load_le32(value + 4) << 32;
}

static bool bytes_nonzero(const uint8_t *value, size_t size)
{
	size_t index;

	for (index = 0; index < size; index++)
		if (value[index])
			return true;
	return false;
}

static void sha256_text(struct ebpfos_sha256 *sha, const char *text)
{
	ebpfos_sha256_update(sha, text, strlen(text));
}

static void sha256_digest_text(struct ebpfos_sha256 *sha,
			       const uint8_t digest[32])
{
	static const char digits[] = "0123456789abcdef";
	char text[7 + 64];
	size_t index;

	memcpy(text, "sha256:", 7);
	for (index = 0; index < 32; index++) {
		text[7 + index * 2] = digits[digest[index] >> 4];
		text[8 + index * 2] = digits[digest[index] & 15];
	}
	ebpfos_sha256_update(sha, text, sizeof(text));
}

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

int ebpfos_program_tag(int prog_fd, uint8_t tag[8])
{
	struct bpf_prog_info info = { 0 };
	union bpf_attr attr = {
		.info.bpf_fd = (uint32_t)prog_fd,
		.info.info_len = sizeof(info),
		.info.info = (uint64_t)(uintptr_t)&info,
	};

	if (prog_fd < 0 || !tag) {
		errno = EINVAL;
		return -1;
	}
	if (bpf_syscall(BPF_OBJ_GET_INFO_BY_FD, &attr))
		return -1;
	if (attr.info.info_len < offsetof(struct bpf_prog_info, tag) +
				 sizeof(info.tag) ||
	    !info.id || !info.jited_prog_len ||
	    !bytes_nonzero(info.tag, sizeof(info.tag))) {
		errno = EKEYREJECTED;
		return -1;
	}
	memcpy(tag, info.tag, sizeof(info.tag));
	return 0;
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

/*
 * One instruction range of the BPF_PROG_LOAD image.  A component entry owns
 * its own subprogram closure, so the image is the entry section followed by
 * the shared BPF-to-BPF closure section; every relocation is resolved against
 * whichever range actually contains the patched instruction.
 */
struct ebpfos_image_section {
	unsigned int index;
	size_t offset;
	size_t count;
};

static struct bpf_insn *image_instruction(
	struct bpf_insn *instructions,
	const struct ebpfos_image_section *sections, size_t section_count,
	unsigned int index, size_t instruction, size_t *flat_index)
{
	size_t position;

	for (position = 0; position < section_count; position++) {
		if (sections[position].index != index)
			continue;
		if (instruction >= sections[position].count)
			return NULL;
		*flat_index = sections[position].offset + instruction;
		return &instructions[*flat_index];
	}
	return NULL;
}

static const char *relocation_symbol_name(const void *data,
					  const Elf64_Shdr *strings,
					  const Elf64_Sym *symbol)
{
	const char *string_table = (const char *)data + strings->sh_offset;
	size_t remaining;

	if (symbol->st_name >= strings->sh_size)
		return NULL;
	remaining = strings->sh_size - symbol->st_name;
	if (!memchr(string_table + symbol->st_name, '\0', remaining))
		return NULL;
	return string_table + symbol->st_name;
}

/*
 * True when the entry section owns a BPF-to-BPF call into `closure_index`.
 * Only such an entry needs a closure extracted; an entry whose callees were
 * fully inlined has nothing to retain and must stay a single self-contained
 * verifier unit.  A malformed relocation table reports "referenced" so the
 * caller fails closed instead of silently dropping a needed helper.
 */
static bool closure_referenced(const void *data, size_t size,
			       const Elf64_Ehdr *header,
			       const Elf64_Shdr *sections,
			       unsigned int entry_index,
			       unsigned int closure_index)
{
	unsigned int i;

	if (!sections)
		return false;
	for (i = 0; i < header->e_shnum; i++) {
		const Elf64_Shdr *relocations = &sections[i];
		const Elf64_Shdr *symbols;
		const Elf64_Sym *symbol_table;
		size_t symbol_count;
		size_t j;

		if (relocations->sh_type != SHT_REL ||
		    relocations->sh_info != entry_index)
			continue;
		if (relocations->sh_link >= header->e_shnum ||
		    relocations->sh_entsize != sizeof(Elf64_Rel) ||
		    relocations->sh_offset > size ||
		    relocations->sh_size > size - relocations->sh_offset ||
		    relocations->sh_size % sizeof(Elf64_Rel))
			return true;
		symbols = &sections[relocations->sh_link];
		if (symbols->sh_type != SHT_SYMTAB ||
		    symbols->sh_entsize != sizeof(Elf64_Sym) ||
		    symbols->sh_offset > size ||
		    symbols->sh_size > size - symbols->sh_offset ||
		    symbols->sh_size % sizeof(Elf64_Sym))
			return true;
		symbol_table = (const Elf64_Sym *)((const char *)data +
						     symbols->sh_offset);
		symbol_count = symbols->sh_size / sizeof(*symbol_table);
		for (j = 0; j < relocations->sh_size / sizeof(Elf64_Rel); j++) {
			const Elf64_Rel *relocation =
				(const Elf64_Rel *)((const char *)data +
					relocations->sh_offset) + j;
			unsigned int symbol_index =
				ELF64_R_SYM(relocation->r_info);

			if (ELF64_R_TYPE(relocation->r_info) != R_BPF_64_32)
				continue;
			if (symbol_index >= symbol_count)
				return true;
			if (symbol_table[symbol_index].st_shndx == closure_index)
				return true;
		}
	}
	return false;
}

struct ebpfos_closure_function {
	size_t start;
	size_t count;
};

/*
 * An entrypoint's own copy of the BPF-to-BPF closure it reaches, rebuilt from
 * the object's shared `.text`.  `map[old]` names where original `.text`
 * instruction `old` landed, or SIZE_MAX when it is not part of this entry's
 * closure.
 */
struct ebpfos_closure_image {
	struct bpf_insn *instructions;
	size_t count;
	size_t *map;
	size_t map_count;
};

static void sort_closure_functions(struct ebpfos_closure_function *functions,
				   size_t count)
{
	size_t index;

	for (index = 1; index < count; index++) {
		struct ebpfos_closure_function value = functions[index];
		size_t position = index;

		while (position && functions[position - 1].start > value.start) {
			functions[position] = functions[position - 1];
			position--;
		}
		functions[position] = value;
	}
}

static int closure_function_of(const struct ebpfos_closure_function *functions,
			       size_t function_count, size_t instruction)
{
	size_t index;

	for (index = 0; index < function_count; index++)
		if (instruction >= functions[index].start &&
		    instruction - functions[index].start < functions[index].count)
			return (int)index;
	return -1;
}

/*
 * Read the subprogram layout of the closure section from its FUNC symbols.
 * The functions must exactly tile the section: a gap or overlap means the
 * object does not describe a closed set of helper bodies, and guessing would
 * risk admitting an unverified instruction range.
 */
static int collect_closure_functions(const void *data, size_t size,
				     const Elf64_Ehdr *header,
				     const Elf64_Shdr *sections,
				     unsigned int closure_index,
				     size_t closure_count,
				     struct ebpfos_closure_function *functions,
				     size_t capacity, size_t *count_out)
{
	unsigned int i;
	size_t count = 0;
	size_t next = 0;
	size_t index;

	for (i = 0; i < header->e_shnum; i++) {
		const Elf64_Shdr *table = &sections[i];
		const Elf64_Sym *symbols;
		size_t symbol_count;
		size_t j;

		if (table->sh_type != SHT_SYMTAB)
			continue;
		if (table->sh_entsize != sizeof(Elf64_Sym) ||
		    table->sh_offset > size ||
		    table->sh_size > size - table->sh_offset ||
		    table->sh_size % sizeof(Elf64_Sym))
			return -1;
		symbols = (const Elf64_Sym *)((const char *)data +
					      table->sh_offset);
		symbol_count = table->sh_size / sizeof(*symbols);
		for (j = 0; j < symbol_count; j++) {
			const Elf64_Sym *symbol = &symbols[j];

			if (ELF64_ST_TYPE(symbol->st_info) != STT_FUNC ||
			    symbol->st_shndx != closure_index || !symbol->st_size)
				continue;
			if (symbol->st_value % sizeof(struct bpf_insn) ||
			    symbol->st_size % sizeof(struct bpf_insn) ||
			    symbol->st_value / sizeof(struct bpf_insn) >
				closure_count ||
			    symbol->st_size / sizeof(struct bpf_insn) >
				closure_count -
				symbol->st_value / sizeof(struct bpf_insn))
				return -1;
			if (count == capacity)
				return -1;
			functions[count].start =
				symbol->st_value / sizeof(struct bpf_insn);
			functions[count].count =
				symbol->st_size / sizeof(struct bpf_insn);
			count++;
		}
	}
	if (!count)
		return -1;
	sort_closure_functions(functions, count);
	for (index = 0; index < count; index++) {
		if (functions[index].start != next)
			return -1;
		next += functions[index].count;
	}
	if (next != closure_count)
		return -1;
	*count_out = count;
	return 0;
}

/*
 * Rebuild `closure_index` as only the subprograms the entry section reaches,
 * relinking every relocatable entry-to-helper call and every helper-to-helper
 * call into the extracted image.  Each entrypoint therefore keeps its own
 * helper closure in one verifier unit while the logical component still
 * publishes one object with many entrypoints.
 */
static int build_closure_image(const void *data, size_t size,
			       const Elf64_Ehdr *header,
			       const Elf64_Shdr *sections,
			       unsigned int entry_index,
			       unsigned int closure_index,
			       const struct bpf_insn *entry,
			       size_t entry_count,
			       const struct bpf_insn *closure,
			       size_t closure_count,
			       struct ebpfos_closure_image *image)
{
	struct ebpfos_closure_function *functions;
	bool *reachable;
	size_t function_count = 0;
	size_t *queue;
	size_t head = 0, tail = 0;
	unsigned int i;
	size_t index;

	image->instructions = NULL;
	image->count = 0;
	image->map = NULL;
	image->map_count = 0;
	functions = malloc(closure_count * sizeof(*functions));
	reachable = calloc(closure_count, sizeof(*reachable));
	queue = malloc(closure_count * sizeof(*queue));
	image->map = malloc(closure_count * sizeof(*image->map));
	image->instructions = malloc(closure_count *
				     sizeof(*image->instructions));
	if (!functions || !reachable || !queue || !image->map ||
	    !image->instructions)
		goto fail;
	for (index = 0; index < closure_count; index++)
		image->map[index] = SIZE_MAX;
	if (collect_closure_functions(data, size, header, sections,
				      closure_index, closure_count, functions,
				      closure_count, &function_count))
		goto fail;

	/* Seed the reachable set with the entry's own relocatable calls. */
	for (i = 0; i < header->e_shnum; i++) {
		const Elf64_Shdr *relocations = &sections[i];
		const Elf64_Shdr *symbols;
		const Elf64_Sym *symbol_table;
		size_t symbol_count;
		size_t j;

		if (relocations->sh_type != SHT_REL ||
		    relocations->sh_info != entry_index)
			continue;
		if (relocations->sh_link >= header->e_shnum ||
		    relocations->sh_entsize != sizeof(Elf64_Rel) ||
		    relocations->sh_offset > size ||
		    relocations->sh_size > size - relocations->sh_offset ||
		    relocations->sh_size % sizeof(Elf64_Rel))
			goto fail;
		symbols = &sections[relocations->sh_link];
		if (symbols->sh_type != SHT_SYMTAB ||
		    symbols->sh_entsize != sizeof(Elf64_Sym) ||
		    symbols->sh_offset > size ||
		    symbols->sh_size > size - symbols->sh_offset ||
		    symbols->sh_size % sizeof(Elf64_Sym))
			goto fail;
		symbol_table = (const Elf64_Sym *)((const char *)data +
						     symbols->sh_offset);
		symbol_count = symbols->sh_size / sizeof(*symbol_table);
		for (j = 0; j < relocations->sh_size / sizeof(Elf64_Rel); j++) {
			const Elf64_Rel *relocation =
				(const Elf64_Rel *)((const char *)data +
					relocations->sh_offset) + j;
			unsigned int symbol_index =
				ELF64_R_SYM(relocation->r_info);
			size_t instruction_index;
			size_t callee;
			int function;

			if (ELF64_R_TYPE(relocation->r_info) != R_BPF_64_32)
				continue;
			if (symbol_index >= symbol_count ||
			    symbol_table[symbol_index].st_shndx != closure_index)
				continue;
			instruction_index = relocation->r_offset /
					    sizeof(struct bpf_insn);
			if (instruction_index >= entry_count)
				goto fail;
			callee = (size_t)(int64_t)entry[instruction_index].imm + 1;
			if (callee >= closure_count)
				goto fail;
			function = closure_function_of(functions, function_count,
						       callee);
			if (function < 0)
				goto fail;
			if (!reachable[function]) {
				reachable[function] = true;
				queue[tail++] = (size_t)function;
			}
		}
	}

	/* Follow the helper-to-helper calls each reachable body already links. */
	while (head < tail) {
		size_t function = queue[head++];
		size_t position;

		for (position = 0; position < functions[function].count;
		     position++) {
			size_t at = functions[function].start + position;
			int64_t target;
			int callee;

			if (closure[at].code != (BPF_JMP | BPF_CALL) ||
			    closure[at].src_reg != BPF_PSEUDO_CALL ||
			    closure[at].off)
				continue;
			/*
			 * Inside the closure section BPF-to-BPF calls are already
			 * self-relative in both directions, so follow the raw
			 * target rather than assuming a sign.
			 */
			target = (int64_t)at + 1 + closure[at].imm;
			if (target < 0 || (uint64_t)target >= closure_count)
				goto fail;
			callee = closure_function_of(functions, function_count,
						     (size_t)target);
			if (callee < 0)
				goto fail;
			if (!reachable[callee]) {
				reachable[callee] = true;
				queue[tail++] = (size_t)callee;
			}
		}
	}
	if (!tail)
		goto fail;

	/* Assign each retained instruction its new position first. */
	for (index = 0; index < function_count; index++) {
		size_t position;

		if (!reachable[index])
			continue;
		for (position = 0; position < functions[index].count;
		     position++) {
			size_t at = functions[index].start + position;

			image->map[at] = image->count++;
		}
	}
	/*
	 * Then copy the retained bodies.  Helper-to-helper calls stay
	 * self-relative and are copied verbatim; the entry-to-helper calls are
	 * relinked by patch_relocations through this same map.
	 */
	for (index = 0; index < function_count; index++) {
		size_t position;

		if (!reachable[index])
			continue;
		for (position = 0; position < functions[index].count;
		     position++) {
			size_t at = functions[index].start + position;
			size_t new = image->map[at];

			if (closure[at].code == (BPF_JMP | BPF_CALL) &&
			    closure[at].src_reg == BPF_PSEUDO_CALL &&
			    !closure[at].off) {
				int64_t target = (int64_t)at + 1 +
						 closure[at].imm;

				if (target < 0 ||
				    (uint64_t)target >= closure_count ||
				    image->map[target] == SIZE_MAX)
					goto fail;
			}
			image->instructions[new] = closure[at];
		}
	}
	image->map_count = closure_count;
	free(queue);
	free(reachable);
	free(functions);
	return 0;

fail:
	free(queue);
	free(reachable);
	free(functions);
	free(image->instructions);
	free(image->map);
	image->instructions = NULL;
	image->map = NULL;
	image->count = 0;
	image->map_count = 0;
	return -1;
}

static void release_closure_image(struct ebpfos_closure_image *image)
{
	free(image->instructions);
	free(image->map);
	image->instructions = NULL;
	image->map = NULL;
	image->count = 0;
	image->map_count = 0;
}

static int patch_relocations(const void *data, size_t size,
			     const Elf64_Ehdr *header,
			     const Elf64_Shdr *sections,
			     struct bpf_insn *instructions,
			     size_t total_instructions,
			     const struct ebpfos_image_section *image_sections,
			     size_t image_section_count,
			     const size_t *closure_map,
			     size_t closure_map_count,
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
		size_t relocation_count;
		size_t symbol_count;
		size_t position;
		size_t j;
		bool in_image = false;

		if (relocations->sh_type != SHT_REL &&
		    relocations->sh_type != SHT_RELA)
			continue;
		for (position = 0; position < image_section_count; position++)
			if (image_sections[position].index == relocations->sh_info)
				in_image = true;
		if (!in_image)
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
		symbol_count = symbols->sh_size / sizeof(*symbol_table);
		relocation_count = relocations->sh_size / sizeof(Elf64_Rel);
		for (j = 0; j < relocation_count; j++) {
			const Elf64_Rel *relocation =
				(const Elf64_Rel *)((const char *)data +
					relocations->sh_offset) + j;
			unsigned int symbol_index = ELF64_R_SYM(relocation->r_info);
			unsigned int type = ELF64_R_TYPE(relocation->r_info);
			const Elf64_Sym *symbol;
			const char *name;
			size_t instruction_index;
			size_t flat_index;
			size_t kfunc_index;
			int map_fd = -1;

			if (symbol_index >= symbol_count ||
			    relocation->r_offset % sizeof(struct bpf_insn))
				return -1;
			symbol = &symbol_table[symbol_index];
			name = relocation_symbol_name(data, strings, symbol);
			if (!name)
				return -1;
			instruction_index = relocation->r_offset /
					    sizeof(struct bpf_insn);
			if (type == R_BPF_64_64) {
				struct bpf_insn *map_insn;
				size_t map_index;

				if (opts->map_symbol && opts->map_fd >= 0 &&
				    !strcmp(name, opts->map_symbol))
					map_fd = opts->map_fd;
				for (map_index = 0; map_fd < 0 && opts->maps &&
				     map_index < opts->map_count; map_index++)
					if (opts->maps[map_index].symbol &&
					    !strcmp(name, opts->maps[map_index].symbol))
						map_fd = opts->maps[map_index].fd;

				if (map_fd < 0 || ELF64_ST_TYPE(symbol->st_info) !=
					STT_OBJECT ||
				    symbol->st_shndx == SHN_UNDEF ||
				    symbol->st_shndx >= header->e_shnum)
					return -1;
				map_insn = image_instruction(instructions,
					image_sections, image_section_count,
					relocations->sh_info, instruction_index,
					&flat_index);
				if (!map_insn || flat_index + 1 >= total_instructions ||
				    map_insn[0].code !=
					(BPF_LD | BPF_DW | BPF_IMM) ||
				    map_insn[0].src_reg != 0 ||
				    map_insn[0].off != 0 ||
				    map_insn[1].code != 0 ||
				    map_insn[1].dst_reg != 0 ||
				    map_insn[1].src_reg != 0 ||
				    map_insn[1].off != 0 ||
				    map_insn[1].imm != 0)
					return -1;
				map_insn[0].src_reg = BPF_PSEUDO_MAP_FD;
				map_insn[0].imm = map_fd;
				map_insn[1].imm = 0;
				map_patched++;
			} else if (type == R_BPF_64_32 && opts->kfuncs &&
				   opts->kfunc_count &&
				   symbol->st_shndx == SHN_UNDEF) {
				struct bpf_insn *call_insn;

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
				call_insn = image_instruction(instructions,
					image_sections, image_section_count,
					relocations->sh_info, instruction_index,
					&flat_index);
				if (!call_insn || symbol->st_shndx != SHN_UNDEF ||
				    call_insn[0].code != (BPF_JMP | BPF_CALL) ||
				    call_insn[0].src_reg != BPF_PSEUDO_CALL ||
				    call_insn[0].off ||
				    call_insn[0].imm != -1)
					return -1;
				if (opts->kfuncs[kfunc_index].call_type ==
				    EBPFOS_BPF_RELOC_KOP) {
					if (!flat_index ||
					    instructions[flat_index - 1].code !=
						(BPF_ALU64 | BPF_MOV | BPF_K) ||
					    instructions[flat_index - 1].src_reg !=
						BPF_PSEUDO_KOP_SIDECAR)
						return -1;
					call_insn[0].src_reg =
						BPF_PSEUDO_KOP_CALL;
				} else {
					call_insn[0].src_reg =
						BPF_PSEUDO_KFUNC_CALL;
				}
				call_insn[0].imm = opts->kfuncs[kfunc_index].btf_id;
				kfunc_patched++;
				kfunc_seen |= 1ULL << kfunc_index;
			} else if (type == R_BPF_64_32 && image_section_count > 1 &&
				   symbol->st_shndx ==
					image_sections[1].index) {
				/*
				 * The entry retains only the BPF-to-BPF closure it
				 * reaches.  LLVM records the callee's index inside
				 * the object's shared closure section as `imm + 1`,
				 * so the raw call immediate is
				 * `callee_index - 1`; the extracted image maps
				 * that callee to its new position, and the entry
				 * and its callees form one verifier unit and one
				 * file descriptor without unreachable helper bodies.
				 */
				struct bpf_insn *call_insn;
				size_t callee;
				size_t target;

				call_insn = image_instruction(instructions,
					image_sections, image_section_count,
					relocations->sh_info, instruction_index,
					&flat_index);
				if (!call_insn ||
				    call_insn[0].code != (BPF_JMP | BPF_CALL) ||
				    call_insn[0].src_reg != BPF_PSEUDO_CALL ||
				    call_insn[0].off)
					return -1;
				callee = (size_t)call_insn[0].imm + 1;
				if (!closure_map || callee >= closure_map_count)
					return -1;
				target = closure_map[callee];
				if (target == SIZE_MAX)
					return -1;
				call_insn[0].src_reg = BPF_PSEUDO_CALL;
				call_insn[0].imm = (int32_t)((int64_t)target +
					(int64_t)image_sections[1].offset -
					(int64_t)flat_index - 1);
			} else {
				return -1;
			}
		}
	}
	return ((opts->map_symbol || opts->map_count) ? !map_patched : map_patched) ||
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

int ebpfos_build_program_image(const void *data, size_t size,
			       const char *source, const char *section,
			       const struct ebpfos_program_load_opts *opts,
			       struct bpf_insn **instructions_out,
			       size_t *instruction_count_out)
{
	const Elf64_Ehdr *header;
	const Elf64_Shdr *sections;
	const Elf64_Shdr *program;
	const Elf64_Shdr *closure;
	struct ebpfos_image_section image_sections[2];
	struct ebpfos_closure_image closure_image = { 0 };
	unsigned int image_count = 0;
	struct bpf_insn *instructions = NULL;
	size_t entry_count;
	size_t instruction_count;
	unsigned int program_index = 0;
	unsigned int closure_index = 0;
	int rc;

	if (!data || !size || !source || !section || !opts ||
	    !instructions_out || !instruction_count_out) {
		errno = EINVAL;
		return -1;
	}
	sections = elf_sections(data, size, &header);
	program = find_section(data, size, section, &program_index);
	if (!program || !program->sh_size ||
	    program->sh_size % sizeof(struct bpf_insn)) {
		errno = ENOEXEC;
		return -1;
	}
	entry_count = program->sh_size / sizeof(struct bpf_insn);
	instruction_count = entry_count;
	image_sections[image_count].index = program_index;
	image_sections[image_count].offset = 0;
	image_sections[image_count].count = entry_count;
	image_count++;

	/*
	 * A component entry owns its BPF-to-BPF subprogram closure.  Local
	 * functions live in the object's shared `.text` section; extract only
	 * the subprograms this entry reaches, relinked, so the entry and its
	 * callees reach BPF_PROG_LOAD as one verifier unit and one file
	 * descriptor.  Unreachable helper bodies are not carried: the verifier
	 * rejects them as unreachable instructions.
	 */
	closure = find_section(data, size, ".text", &closure_index);
	if (sections && closure && closure_index != program_index &&
	    closure_referenced(data, size, header, sections, program_index,
			       closure_index)) {
		size_t closure_count;

		if (!closure->sh_size ||
		    closure->sh_size % sizeof(struct bpf_insn)) {
			errno = ENOEXEC;
			fprintf(stderr, "%s: malformed BPF-to-BPF closure in %s\n",
				source, section);
			return -1;
		}
		closure_count = closure->sh_size / sizeof(struct bpf_insn);
		if (build_closure_image(data, size, header, sections,
					program_index, closure_index,
					(const void *)((const char *)data +
						program->sh_offset),
					entry_count,
					(const void *)((const char *)data +
						closure->sh_offset),
					closure_count, &closure_image)) {
			errno = ENOEXEC;
			fprintf(stderr, "%s: unlinked BPF-to-BPF closure in %s\n",
				source, section);
			return -1;
		}
		image_sections[image_count].index = closure_index;
		image_sections[image_count].offset = entry_count;
		image_sections[image_count].count = closure_image.count;
		image_count++;
		instruction_count += closure_image.count;
	}
	instructions = malloc(instruction_count * sizeof(struct bpf_insn));
	if (!instructions) {
		release_closure_image(&closure_image);
		return -1;
	}
	memcpy(instructions, (const char *)data + program->sh_offset,
	       program->sh_size);
	if (image_count > 1)
		memcpy(instructions + entry_count, closure_image.instructions,
		       closure_image.count * sizeof(struct bpf_insn));
	rc = !sections ? -1 : patch_relocations(data, size, header, sections,
					       instructions, instruction_count,
					       image_sections, image_count,
					       closure_image.map,
					       closure_image.map_count, opts);
	release_closure_image(&closure_image);
	if (rc) {
		errno = ENOEXEC;
		fprintf(stderr, "%s: unsupported relocation in section %s\n",
			source, section);
		free(instructions);
		return -1;
	}
	*instructions_out = instructions;
	*instruction_count_out = instruction_count;
	return 0;
}

int ebpfos_load_program_snapshot(const void *data, size_t size,
				 const char *source, const char *section,
				 const struct ebpfos_program_load_opts *opts)
{
	static const char license[] = "GPL";
	union bpf_attr attr = { 0 };
	struct bpf_insn *instructions = NULL;
	char *log = NULL;
	size_t log_size = 0;
	size_t instruction_count = 0;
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
	/* Build the BPF_PROG_LOAD image once through the shared builder. */
	if (ebpfos_build_program_image(data, size, source, section, opts,
				       &instructions, &instruction_count))
		goto out;
	if (opts->load_image_sha256)
		ebpfos_measure_load_image(instructions, instruction_count,
					  opts->load_image_sha256);
	if (opts->exact_insn_count)
		*opts->exact_insn_count = (uint32_t)instruction_count;

	log_size = opts->prog_flags & EBPFOS_BPF_F_PROVIDER ?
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

int ebpfos_load_packed_program_snapshot(
	const void *data, size_t size, const char *source, const char *entrypoint,
	const struct ebpfos_program_load_opts *opts)
{
	static const char license[] = "GPL";
	union bpf_attr attr = { 0 };
	const struct bpf_insn *instructions = data;
	char *log = NULL;
	size_t log_size = 0;
	size_t instruction_count;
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
	if (!data || !size || size % sizeof(*instructions) || !source ||
	    !entrypoint || !opts) {
		load_errno = EINVAL;
		goto out;
	}
	instruction_count = size / sizeof(*instructions);
	if (!instruction_count || instruction_count > UINT32_MAX) {
		load_errno = EOVERFLOW;
		goto out;
	}
	if (opts->load_image_sha256 &&
	    ebpfos_measure_load_image(instructions, instruction_count,
				      opts->load_image_sha256)) {
		load_errno = errno ? errno : EINVAL;
		goto out;
	}
	if (opts->exact_insn_count)
		*opts->exact_insn_count = (uint32_t)instruction_count;

	log_size = opts->prog_flags & EBPFOS_BPF_F_PROVIDER ?
		EBPFOS_PROVIDER_VERIFIER_LOG_SIZE :
		EBPFOS_DEFAULT_VERIFIER_LOG_SIZE;
	log = calloc(1, log_size);
	if (!log) {
		load_errno = errno;
		goto out;
	}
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
			load_errno = ENOSPC;
		}
	}
	if (fd < 0) {
		log_truncated = load_errno == ENOSPC;
		fprintf(stderr,
			"BPF_PROG_LOAD %s/%s: %s (log=%zu true=%u verifier_log=%s)\n%s\n",
			source, entrypoint, strerror(load_errno), log_size,
			attr.log_true_size,
			log_truncated ? "TRUNCATED" : "COMPLETE", log);
	}
out:
	if (fd < 0 && !load_errno)
		load_errno = errno ? errno : EIO;
	record_verifier_diagnostic(opts ? opts->diagnostic : NULL, log, log_size,
				   attr.log_true_size, load_errno,
				   fd < 0 && load_errno == ENOSPC);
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
	free(prepared->bindings);
	if (prepared->metadata_map_owned)
		close(prepared->metadata_map_fd);
	prepared->fds = NULL;
	prepared->count = 0;
	prepared->bindings = NULL;
	prepared->binding_count = 0;
	prepared->metadata_map_fd = -1;
	prepared->metadata_map_owned = 0;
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

	if (prepared && !prepared->fds && !prepared->count &&
	    !prepared->bindings && !prepared->binding_count) {
		prepared->metadata_map_fd = -1;
		prepared->failed_member = SIZE_MAX;
		prepared->prepare_errno = 0;
		prepared->admission_stage = EBPFOS_PACKAGE_ADMISSION_NONE;
		prepared->admission_errno = 0;
	}
	if (!data || !size || !source || !members || !member_count || !prepared ||
	    prepared->fds || prepared->count || prepared->bindings ||
	    prepared->binding_count || !loader) {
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

int ebpfos_prepare_program_artifacts(
	const struct ebpfos_program_artifact *artifacts, size_t artifact_count,
	struct ebpfos_prepared_program_set *prepared)
{
	size_t index;
	int saved_errno;

	if (!artifacts || !artifact_count || !prepared || prepared->fds ||
	    prepared->count || prepared->bindings || prepared->binding_count ||
	    artifact_count > SIZE_MAX / sizeof(*prepared->fds)) {
		errno = EINVAL;
		if (prepared && !prepared->fds && !prepared->count)
			ebpfos_discard_prepared_program_set(prepared);
		return -1;
	}
	prepared->failed_member = SIZE_MAX;
	prepared->prepare_errno = 0;
	prepared->admission_stage = EBPFOS_PACKAGE_ADMISSION_NONE;
	prepared->admission_errno = 0;
	prepared->fds = malloc(artifact_count * sizeof(*prepared->fds));
	if (!prepared->fds) {
		if (prepared->metadata_map_owned)
			ebpfos_discard_prepared_program_set(prepared);
		return -1;
	}
	for (index = 0; index < artifact_count; index++) {
		const struct ebpfos_program_artifact *artifact = &artifacts[index];
		struct ebpfos_program_load_opts opts;
		uint8_t digest[32];
		uint32_t instructions = 0;

		if (!artifact->data || !artifact->size || !artifact->source ||
		    !artifact->section || !artifact->opts ||
		    !artifact->expected_insn_count) {
			errno = EINVAL;
			goto rollback;
		}
		opts = *artifact->opts;
		opts.load_image_sha256 = digest;
		opts.exact_insn_count = &instructions;
		switch (artifact->format) {
		case EBPFOS_PROGRAM_ARTIFACT_ELF:
			prepared->fds[index] = ebpfos_load_program_snapshot(
				artifact->data, artifact->size, artifact->source,
				artifact->section, &opts);
			break;
		case EBPFOS_PROGRAM_ARTIFACT_PACKED:
			prepared->fds[index] = ebpfos_load_packed_program_snapshot(
				artifact->data, artifact->size, artifact->source,
				artifact->section, &opts);
			break;
		default:
			errno = EINVAL;
			goto rollback;
		}
		if (prepared->fds[index] < 0)
			goto rollback;
		prepared->count++;
		if (instructions != artifact->expected_insn_count ||
		    memcmp(digest, artifact->expected_load_image_sha256,
			   sizeof(digest))) {
			errno = EKEYREJECTED;
			goto rollback;
		}
	}
	return 0;

rollback:
	saved_errno = errno ? errno : EIO;
	ebpfos_discard_prepared_program_set(prepared);
	prepared->failed_member = index;
	prepared->prepare_errno = saved_errno;
	errno = saved_errno;
	return -1;
}

int ebpfos_prepare_metadata_map(
	struct ebpfos_prepared_program_set *prepared, uint32_t value_size,
	uint32_t max_entries, const struct ebpfos_metadata_value *values,
	size_t value_count)
{
	uint8_t *value = NULL;
	size_t index;
	int fd = -1;

	if (!prepared || prepared->metadata_map_owned || !value_size ||
	    !max_entries || !values || !value_count || value_count > max_entries) {
		errno = EINVAL;
		return -1;
	}
	value = calloc(1, value_size);
	if (!value)
		return -1;
	fd = ebpfos_create_array_map(sizeof(uint32_t), value_size, max_entries, 0);
	if (fd < 0)
		goto fail;
	for (index = 0; index < value_count; index++) {
		if (!values[index].data || !values[index].size ||
		    values[index].size > value_size ||
		    values[index].key >= max_entries) {
			errno = EINVAL;
			goto fail;
		}
		memset(value, 0, value_size);
		memcpy(value, values[index].data, values[index].size);
		if (ebpfos_map_update(fd, &values[index].key, value, BPF_ANY))
			goto fail;
	}
	if (ebpfos_map_freeze(fd))
		goto fail;
	free(value);
	prepared->metadata_map_fd = fd;
	prepared->metadata_map_owned = 1;
	return 0;

fail:
	if (fd >= 0)
		close(fd);
	free(value);
	return -1;
}

static int continuation_artifact_digests(
	const struct ebpfos_program_artifact *artifacts, size_t artifact_count,
	uint8_t (*content)[32], uint8_t session[32])
{
	struct ebpfos_sha256 sha;
	const uint8_t separator = 0;
	size_t index, prior;
	char number[32];

	ebpfos_sha256_init(&sha);
	sha256_text(&sha, "ebpfos-entrypoint-program-set-v1");
	for (index = 0; index < artifact_count; index++) {
		const struct ebpfos_program_artifact *artifact = &artifacts[index];
		struct ebpfos_sha256 content_sha;

		if (!artifact->data || !artifact->size ||
		    !bytes_nonzero(artifact->component_identity, 32) ||
		    !artifact->role_type ||
		    !bytes_nonzero(artifact->contract_digest, 32))
			return -1;
		for (prior = 0; prior < index; prior++)
			if (!memcmp(artifact->component_identity,
				    artifacts[prior].component_identity, 32) ||
			    artifact->role_type == artifacts[prior].role_type)
				return -1;
		ebpfos_sha256_init(&content_sha);
		ebpfos_sha256_update(&content_sha, artifact->data, artifact->size);
		ebpfos_sha256_final(&content_sha, content[index]);
		ebpfos_sha256_update(&sha, &separator, sizeof(separator));
		sha256_digest_text(&sha, artifact->component_identity);
		ebpfos_sha256_update(&sha, &separator, sizeof(separator));
		snprintf(number, sizeof(number), "%llu",
			 (unsigned long long)artifact->role_type);
		sha256_text(&sha, number);
		ebpfos_sha256_update(&sha, &separator, sizeof(separator));
		snprintf(number, sizeof(number), "%u", artifact->method_id);
		sha256_text(&sha, number);
		ebpfos_sha256_update(&sha, &separator, sizeof(separator));
		sha256_digest_text(&sha, content[index]);
		ebpfos_sha256_update(&sha, &separator, sizeof(separator));
		sha256_digest_text(&sha, artifact->contract_digest);
	}
	ebpfos_sha256_final(&sha, session);
	return 0;
}

static int continuation_manifest_matches(
	const struct ebpfos_program_artifact *artifacts, size_t artifact_count,
	const uint8_t *manifest, size_t manifest_size)
{
	uint8_t (*content)[32] = NULL;
	uint8_t session[32];
	uint32_t edge_count;
	size_t edge_index, member_index;
	int result = -1;

	if (!artifacts || !artifact_count || artifact_count > 64 || !manifest ||
	    manifest_size != EBPFOS_CONTINUATION_MANIFEST_BYTES ||
	    load_le32(manifest) != 1 || load_le32(manifest + 8) ||
	    load_le32(manifest + 12))
		goto reject;
	edge_count = load_le32(manifest + 4);
	if (!edge_count || edge_count > EBPFOS_CONTINUATION_EDGE_MAX ||
	    !bytes_nonzero(manifest + 16, 32))
		goto reject;
	content = calloc(artifact_count, sizeof(*content));
	if (!content)
		return -1;
	if (continuation_artifact_digests(artifacts, artifact_count, content,
					  session) ||
	    memcmp(session, manifest + 16, sizeof(session)))
		goto reject;
	for (edge_index = 0; edge_index < EBPFOS_CONTINUATION_EDGE_MAX;
	     edge_index++) {
		const uint8_t *edge = manifest + EBPFOS_CONTINUATION_HEADER_BYTES +
			edge_index * EBPFOS_CONTINUATION_EDGE_BYTES;
		bool matched = false;

		if (edge_index >= edge_count) {
			if (bytes_nonzero(edge, EBPFOS_CONTINUATION_EDGE_BYTES))
				goto reject;
			continue;
		}
		if (load_le64(edge) != edge_index ||
		    !bytes_nonzero(edge + 8, 16) ||
		    !bytes_nonzero(edge + 24, 16) ||
		    !load_le64(edge + 40) || !load_le32(edge + 48) ||
		    load_le32(edge + 52) < 1 || load_le32(edge + 52) > 3 ||
		    load_le32(edge + 56) != 1 || load_le32(edge + 60) ||
		    !bytes_nonzero(edge + 96, 32))
			goto reject;
		for (member_index = 0; member_index < artifact_count;
		     member_index++) {
			const struct ebpfos_program_artifact *artifact =
				&artifacts[member_index];

			if (memcmp(edge + 24, artifact->component_identity, 16))
				continue;
			if (matched || load_le64(edge + 40) != artifact->role_type ||
			    load_le32(edge + 48) != artifact->method_id ||
			    memcmp(edge + 128, content[member_index], 32) ||
			    memcmp(edge + 160, artifact->contract_digest, 32))
				goto reject;
			matched = true;
		}
		if (!matched)
			goto reject;
	}
	result = 0;
reject:
	free(content);
	if (result) {
		errno = EKEYREJECTED;
		return -1;
	}
	return 0;
}

int ebpfos_prepare_continuation_artifacts(
	const struct ebpfos_program_artifact *artifacts, size_t artifact_count,
	const void *import_manifest, size_t import_manifest_size,
	const void *continuation_manifest, size_t continuation_manifest_size,
	struct ebpfos_prepared_program_set *prepared)
{
	const struct ebpfos_metadata_value metadata[2] = {
		{ 0, import_manifest, import_manifest_size },
		{ 1, continuation_manifest, continuation_manifest_size },
	};
	struct ebpfos_prepared_program_binding *bindings;
	size_t index;

	if (!prepared || prepared->fds || prepared->count || prepared->bindings ||
	    prepared->binding_count ||
	    prepared->metadata_map_owned || !import_manifest ||
	    !import_manifest_size ||
	    import_manifest_size > EBPFOS_CONTINUATION_MANIFEST_BYTES) {
		errno = EINVAL;
		return -1;
	}
	if (continuation_manifest_matches(artifacts, artifact_count,
					  continuation_manifest,
					  continuation_manifest_size))
		return -1;
	if (ebpfos_prepare_metadata_map(prepared,
					EBPFOS_CONTINUATION_MANIFEST_BYTES, 2,
					metadata, 2) ||
	    ebpfos_prepare_program_artifacts(artifacts, artifact_count, prepared)) {
		int saved_errno = errno;

		ebpfos_discard_prepared_program_set(prepared);
		errno = saved_errno;
		return -1;
	}
	bindings = calloc(artifact_count, sizeof(*bindings));
	if (!bindings) {
		int saved_errno = errno;

		ebpfos_discard_prepared_program_set(prepared);
		errno = saved_errno;
		return -1;
	}
	for (index = 0; index < artifact_count; index++) {
		struct ebpfos_sha256 sha;

		memcpy(bindings[index].component_identity,
		       artifacts[index].component_identity,
		       sizeof(bindings[index].component_identity));
		bindings[index].role_type = artifacts[index].role_type;
		bindings[index].method_id = artifacts[index].method_id;
		memcpy(bindings[index].contract_digest,
		       artifacts[index].contract_digest,
		       sizeof(bindings[index].contract_digest));
		ebpfos_sha256_init(&sha);
		ebpfos_sha256_update(&sha, artifacts[index].data,
				     artifacts[index].size);
		ebpfos_sha256_final(&sha, bindings[index].content_digest);
	}
	prepared->bindings = bindings;
	prepared->binding_count = artifact_count;
	return 0;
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

int ebpfos_publish_program_set_and_close(
	struct ebpfos_prepared_program_set *prepared,
	uint64_t expected_epoch, uint64_t target_epoch,
	const struct ebpfos_package_admission_ops *ops)
{
	int result;
	int saved_errno;

	result = ebpfos_admit_and_publish_program_set(
		prepared, expected_epoch, target_epoch, ops);
	saved_errno = result ? errno : 0;
	/* The publisher holds its own references after commit.  These descriptors
	 * belong only to this transaction and must not escape either outcome. */
	ebpfos_discard_prepared_program_set(prepared);
	if (result)
		errno = saved_errno;
	return result;
}

int ebpfos_load_component_program(const char *path, const char *section)
{
	const struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT,
		.map_fd = -1,
	};

	return ebpfos_load_program(path, section, &opts);
}
