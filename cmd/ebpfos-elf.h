/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_ELF_H
#define EBPFOS_ELF_H

#include <stddef.h>
#include <stdint.h>

/* Mirrors the pinned kernel fork without depending on the host's bpf.h. */
#define EBPFOS_BPF_F_PROVIDER (1U << 8)
#define EBPFOS_BPF_F_META (1U << 9)
#define EBPFOS_BPF_F_COMPONENT (1U << 10)

struct ebpfos_kfunc_relocation {
	const char *symbol;
	uint32_t btf_id;
	/* Zero keeps the ordinary kfunc ABI; KOperation is explicit. */
	uint32_t call_type;
};

#define EBPFOS_BPF_RELOC_KFUNC 0U
#define EBPFOS_BPF_RELOC_KOP 1U

struct ebpfos_program_load_opts {
	uint32_t prog_type;
	uint32_t prog_flags;
	const char *map_symbol;
	int map_fd;
	const struct ebpfos_kfunc_relocation *kfuncs;
	size_t kfunc_count;
	/* Optional admission identity of the exact BPF_PROG_LOAD image. */
	uint8_t *load_image_sha256;
	uint32_t *exact_insn_count;
};

/* Compute the one bounded verifier-log retry allocation. */
int ebpfos_verifier_log_retry_size(uint32_t true_size, size_t current_size,
				    size_t *retry_size);

/* Hash instructions exactly as bpf_prog_calc_tag(), including map-FD zeroing. */
int ebpfos_measure_load_image(const void *instructions, size_t instruction_count,
			      uint8_t digest[32]);

/*
 * Load one ELF program section.  The deliberately narrow relocation path
 * accepts references to one caller-created map identity and a finite exact set
 * of caller-resolved vmlinux kfunc identities. A program may reference that
 * same map more than once; every relocation must name one declared identity.
 */
int ebpfos_load_program(const char *path, const char *section,
			const struct ebpfos_program_load_opts *opts);

/*
 * Load from a caller-owned immutable snapshot.  Package admission uses this
 * entrypoint so whole-ELF hashing, parsing, relocation, and BPF_PROG_LOAD all
 * consume the same bytes instead of reopening a pathname.
 */
int ebpfos_load_program_snapshot(const void *data, size_t size,
				 const char *source, const char *section,
				 const struct ebpfos_program_load_opts *opts);

int ebpfos_create_array_map(uint32_t key_size, uint32_t value_size,
			    uint32_t max_entries, uint32_t map_flags);
int ebpfos_map_freeze(int map_fd);
int ebpfos_map_lookup(int map_fd, const void *key, void *value);
int ebpfos_map_update(int map_fd, const void *key, const void *value,
			      uint64_t flags);

/*
 * Load one component ELF section using RAW_TRACEPOINT solely as its verifier
 * carrier.  The program is never attached to a Linux tracepoint.
 */
int ebpfos_load_component_program(const char *path, const char *section);

#endif
