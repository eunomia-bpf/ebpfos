// SPDX-License-Identifier: MIT
/*
 * A logical component is not one canonical function.
 *
 * The object has two entrypoints and a shared `.text` closure.  Each entrypoint
 * must be loaded as its own independently verified program that retains exactly
 * the BPF-to-BPF subprograms it reaches: entry.one keeps `base` alone, entry.two
 * keeps `nested` and, through it, `base`.  Grafting the whole closure onto both
 * entries is wrong in both directions -- entry.one would carry an unreachable
 * subprogram, and an entry that dropped its helper would call an unmapped
 * instruction.
 *
 * This unit exercises the ELF side of that contract directly, without a kernel.
 */
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <linux/bpf.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Private seam: the closure extraction is not part of the installed API, so
 * include the implementation rather than adding a test-only entrypoint. */
#include "../../cmd/ebpfos-elf.c"

#define ENTRY_ONE "syscall/entry.one"
#define ENTRY_TWO "syscall/entry.two"
#define BASE_INSNS 4
#define NESTED_INSNS 7

static void *object_image;
static size_t object_size;

static void read_object(const char *path)
{
	object_image = read_file_snapshot(path, &object_size);
	if (!object_image) {
		fprintf(stderr, "cannot read %s\n", path);
		exit(1);
	}
}

/* Extract one entry's closure exactly as the loader does. */
static void extract(const char *section, unsigned int expected_functions,
		    size_t expected_count, const size_t expected_map[],
		    size_t expected_map_count)
{
	const Elf64_Ehdr *header;
	const Elf64_Shdr *sections =
		elf_sections(object_image, object_size, &header);
	const Elf64_Shdr *program;
	const Elf64_Shdr *closure;
	unsigned int program_index = 0;
	unsigned int closure_index = 0;
	struct ebpfos_closure_image image = { 0 };
	size_t closure_count;
	size_t index;
	size_t functions = 0;

	assert(sections);
	program = find_section(object_image, object_size, section,
			       &program_index);
	closure = find_section(object_image, object_size, ".text",
			       &closure_index);
	assert(program && closure && closure->sh_size);
	assert(closure_referenced(object_image, object_size, header, sections,
				  program_index, closure_index));
	closure_count = closure->sh_size / sizeof(struct bpf_insn);
	assert(!build_closure_image(object_image, object_size, header, sections,
				    program_index, closure_index,
				    (const void *)((const char *)object_image +
						   program->sh_offset),
				    program->sh_size / sizeof(struct bpf_insn),
				    (const void *)((const char *)object_image +
						   closure->sh_offset),
				    closure_count, &image));
	assert(image.count == expected_count);
	assert(image.map_count == closure_count);

	/* Every retained instruction is mapped exactly once, and the retained
	 * set is exactly `expected_map`. */
	for (index = 0; index < closure_count; index++) {
		bool wanted = false;
		size_t seen = 0;
		size_t other;

		for (other = 0; other < expected_map_count; other++)
			if (expected_map[other] == index)
				wanted = true;
		if (!wanted) {
			assert(image.map[index] == SIZE_MAX);
			continue;
		}
		assert(image.map[index] != SIZE_MAX);
		for (other = 0; other < closure_count; other++)
			if (image.map[other] == image.map[index])
				seen++;
		assert(seen == 1);
	}

	/*
	 * Count the subprogram boundaries actually retained.  A retained body
	 * ends in an exit whose next retained instruction starts a new body;
	 * this is what distinguishes "kept nested" from "kept only base".
	 */
	for (index = 0; index < image.count; index++)
		if (image.instructions[index].code == (BPF_JMP | BPF_EXIT))
			functions++;
	assert(functions == expected_functions);

	/*
	 * Every retained call must point at a retained instruction inside the
	 * emitted image, never outside it and never at itself.
	 */
	for (index = 0; index < image.count; index++) {
		int64_t target;

		if (image.instructions[index].code != (BPF_JMP | BPF_CALL) ||
		    image.instructions[index].src_reg != BPF_PSEUDO_CALL)
			continue;
		assert(!image.instructions[index].off);
		target = (int64_t)index + 1 + image.instructions[index].imm;
		assert(target >= 0 && (uint64_t)target < image.count);
	}
	release_closure_image(&image);
}

int main(int argc, char **argv)
{
	/* entry.one reaches `base` only: closure instructions 0..3. */
	static const size_t base_only[] = { 0, 1, 2, 3 };
	/* entry.two reaches `nested` (4..10) and, through it, `base`. */
	static const size_t nested_and_base[] =
		{ 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 };

	if (argc != 3) {
		fprintf(stderr, "usage: %s <clokvm.bpf.o> <caller-dispatch.bpf.o>\n",
			argv[0]);
		return 1;
	}
	read_object(argv[1]);
	extract(ENTRY_ONE, 1, BASE_INSNS, base_only,
		sizeof(base_only) / sizeof(base_only[0]));
	extract(ENTRY_TWO, 2, NESTED_INSNS + BASE_INSNS, nested_and_base,
		sizeof(nested_and_base) / sizeof(nested_and_base[0]));
	/* Shared relocation lists can contain imports used by other entrypoints.
	 * The selected closure only needs its own relocations to resolve. */
	{
		struct ebpfos_kfunc_relocation imports[65] = {
			{ .symbol = "other_entry_import", .btf_id = 1 },
		};
		struct ebpfos_program_load_opts opts = {
			.map_symbol = "other_entry_map",
			.map_fd = 3,
			.kfuncs = imports,
			.kfunc_count = 65,
		};
		struct bpf_insn *image = NULL;
		size_t count = 0;

		assert(!ebpfos_build_program_image(object_image, object_size,
			"closure", ENTRY_ONE, &opts, &image, &count));
		assert(image && count > BASE_INSNS);
		free(image);
	}

	/*
	 * The negative this change is about: an entry must not graft the whole
	 * closure section.  `entry.one` retains fewer instructions than `.text`
	 * holds, so unreachable helper bodies stay out of its verifier unit.
	 */
	{
		const Elf64_Ehdr *header;
		const Elf64_Shdr *sections =
			elf_sections(object_image, object_size, &header);
		const Elf64_Shdr *closure;
		const Elf64_Shdr *maps;
		unsigned int closure_index = 0;
		unsigned int maps_index = 0;
		unsigned int program_index = 0;
		struct ebpfos_closure_image image = { 0 };

		assert(sections);
		assert(find_section(object_image, object_size, ENTRY_ONE,
				    &program_index));
		closure = find_section(object_image, object_size, ".text",
				       &closure_index);
		assert(closure);
		/* An empty entry has no reachable helper body to retain. */
		assert(build_closure_image(object_image, object_size, header,
					   sections, program_index,
					   closure_index,
					   (const void *)((const char *)object_image +
							  closure->sh_offset),
					   0,
					   (const void *)((const char *)object_image +
							  closure->sh_offset),
					   closure->sh_size /
						sizeof(struct bpf_insn),
					   &image) == -1);
		assert(!image.instructions && !image.count);

		/* A closure section that FUNC symbols do not exactly tile is not
		 * a closed helper set, so extraction fails closed. */
		maps = find_section(object_image, object_size, ".maps",
				    &maps_index);
		if (maps) {
			assert(build_closure_image(object_image, object_size,
						   header, sections,
						   program_index, maps_index,
						   (const void *)0, 0,
						   (const void *)0, 0,
						   &image) == -1);
			assert(!image.instructions && !image.count);
		}
	}

	/* A real import in the selected entrypoint still needs a binding. */
	free(object_image);
	read_object(argv[2]);
	{
		const struct ebpfos_program_load_opts opts = { .map_fd = -1 };
		struct bpf_insn *image = NULL;
		size_t count = 0;

		assert(ebpfos_build_program_image(object_image, object_size,
			"caller", "syscall/ebpfos_dispatch_caller", &opts,
			&image, &count) == -1);
		assert(errno == ENOEXEC && !image);
	}

	printf("COMPONENT_CLOSURE_ENTRYPOINTS_HOST_PASS "
	       "entry_one_helpers=1 entry_two_helpers=2 shared_helper=1 "
	       "unreachable_excluded=1 fail_closed=1 "
	       "unused_imports_allowed=1 unresolved_import_rejected=1\n");
	return 0;
}
