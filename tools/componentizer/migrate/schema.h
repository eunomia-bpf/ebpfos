/* SPDX-License-Identifier: GPL-2.0 */
#ifndef EBPFOS_MIGRATE_SCHEMA_H
#define EBPFOS_MIGRATE_SCHEMA_H

/* Arena slots retain native alignment; pointers contain offsets or handles. */
enum gm_kind {
	GM_SCALAR, GM_OWNED, GM_FOREIGN, GM_LOCK, GM_LINK, GM_REF,
	GM_UNSUPPORTED, GM_ZERO, GM_XARRAY,
};

struct gm_field {
	const char *name;
	unsigned int offset, size; /* native BTF */
	enum gm_kind kind;
	unsigned int child;
	unsigned int count_offset, count_size; /* native; zero size means one */
	unsigned int arena_offset, arena_size;
	unsigned int arena_count_offset, arena_count_size;
};

struct gm_type {
	const char *name;
	unsigned int size, arena_size;
	const struct gm_field *fields;
	unsigned int nfields;
};

#endif
