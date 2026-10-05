/* SPDX-License-Identifier: GPL-2.0 */
/* Generate a new BTF struct version by appending one unsigned integer field. */
#include <bpf/btf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <errno.h>
#include <linux/btf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct copied_field {
	char *name;
	unsigned int type, offset, bit_size;
};

static int add_struct(struct btf *btf, const char *name, unsigned int size,
		      const struct copied_field *fields, unsigned int count,
		      const char *added, unsigned int integer, unsigned int offset)
{
	int id = btf__add_struct(btf, name, size);
	unsigned int i;

	if (id < 0) return id;
	for (i = 0; i < count; i++)
		if (btf__add_field(btf, fields[i].name, fields[i].type,
				   fields[i].offset, fields[i].bit_size) < 0) return -1;
	if (btf__add_field(btf, added, integer, offset * 8, 0) < 0) return -1;
	return id;
}

/* Growing an embedded value would also require relayout of its parent. */
static int embeds(const struct btf *btf, unsigned int id, unsigned int child)
{
	unsigned int remaining = btf__type_cnt(btf);

	while (id && remaining--) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		if (id == child) return 1;
		if (!type) return 1;
		if (btf_is_array(type)) id = btf_array(type)->type;
		else if (btf_is_mod(type) || btf_is_typedef(type)) id = type->type;
		else return 0;
	}
	return id != 0;
}

int main(int argc, char **argv)
{
	struct btf *btf;
	const struct btf_type *old;
	const void *raw;
	struct copied_field *fields = NULL;
	FILE *out;
	unsigned int old_id = 0, count = 0, type_count, i, nfields, bytes, offset, size;
	int integer, newer;

	if (argc != 7) {
		fprintf(stderr, "usage: %s INPUT.btf OLD_STRUCT NEW_STRUCT FIELD BYTES OUTPUT.btf\n", argv[0]);
		return 2;
	}
	bytes = (unsigned int)strtoul(argv[5], NULL, 10);
	if (bytes != 1 && bytes != 2 && bytes != 4 && bytes != 8) return 2;
	btf = btf__parse_raw(argv[1]);
	if (libbpf_get_error(btf)) return 1;
	type_count = btf__type_cnt(btf);
	for (i = 1; i < type_count; i++) {
		const struct btf_type *candidate = btf__type_by_id(btf, i);
		if (!candidate || !btf_is_struct(candidate)) continue;
		if (strcmp(btf__name_by_offset(btf, candidate->name_off), argv[2])) continue;
		old_id = i;
		count++;
	}
	if (count != 1 || (strcmp(argv[2], argv[3]) &&
	    btf__find_by_name_kind(btf, argv[3], BTF_KIND_STRUCT) >= 0)) {
		fprintf(stderr, "source struct missing/ambiguous or target already exists\n");
		btf__free(btf);
		return 1;
	}
	old = btf__type_by_id(btf, old_id);
	nfields = btf_vlen(old);
	fields = calloc(nfields ? nfields : 1, sizeof(*fields));
	if (!fields) goto failed;
	for (i = 0; i < nfields; i++) {
		const struct btf_member *member = btf_members(old) + i;
		const char *name = btf__name_by_offset(btf, member->name_off);
		if (!strcmp(name, argv[4])) goto failed;
		fields[i] = (struct copied_field){
			.name = strdup(name), .type = member->type,
			.offset = btf_member_bit_offset(old, i),
			.bit_size = btf_member_bitfield_size(old, i),
		};
		if (!fields[i].name) goto failed;
	}
	offset = (old->size + bytes - 1) & ~(bytes - 1);
	size = offset + bytes;
	if (!strcmp(argv[2], argv[3])) {
		struct btf *replacement;
		for (i = 1; i < type_count; i++) {
			const struct btf_type *type = btf__type_by_id(btf, i);
			unsigned int j;
			if (!btf_is_struct(type) && !btf_is_union(type)) continue;
			for (j = 0; j < btf_vlen(type); j++)
				if (embeds(btf, btf_members(type)[j].type, old_id)) {
					fprintf(stderr, "embedded source requires parent relayout\n");
					errno = EINVAL;
					goto failed;
				}
		}
		replacement = btf__new_empty();
		if (libbpf_get_error(replacement)) goto failed;
		/* Preserve IDs so every pointer/typedef still names the evolved type. */
		for (i = 1; i < type_count; i++) {
			newer = i == old_id ?
				add_struct(replacement, argv[3], size, fields, nfields,
					   argv[4], type_count, offset) :
				btf__add_type(replacement, btf, btf__type_by_id(btf, i));
			if (newer != (int)i) break;
		}
		integer = btf__add_int(replacement, "__ebpfos_added_unsigned", bytes, 0);
		if (i != type_count || integer != (int)type_count) {
			btf__free(replacement);
			goto failed;
		}
		btf__set_endianness(replacement, btf__endianness(btf));
		btf__free(btf);
		btf = replacement;
	} else {
		integer = btf__add_int(btf, "__ebpfos_added_unsigned", bytes, 0);
		if (integer < 0 || add_struct(btf, argv[3], size, fields, nfields,
					      argv[4], integer, offset) < 0) goto failed;
	}
	raw = btf__raw_data(btf, &size);
	if (!raw) goto failed;
	out = fopen(argv[6], "wb");
	if (!out) goto failed;
	if (fwrite(raw, 1, size, out) != size) {
		fclose(out);
		goto failed;
	}
	if (fclose(out)) goto failed;
	printf("BTF_ADD_FIELD old=%s new=%s field=%s offset=%u bytes=%u\n",
	       argv[2], argv[3], argv[4], offset, bytes);
	for (i = 0; i < nfields; i++) free(fields[i].name);
	free(fields);
	btf__free(btf);
	return 0;
failed:
	fprintf(stderr, "BTF field addition failed: %s\n", strerror(errno));
	for (i = 0; fields && i < nfields; i++) free(fields[i].name);
	free(fields);
	btf__free(btf);
	return 1;
}
