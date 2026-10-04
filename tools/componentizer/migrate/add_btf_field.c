/* SPDX-License-Identifier: GPL-2.0 */
/* Generate a new BTF struct version by appending one unsigned integer field. */
#include <bpf/btf.h>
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
	if (count != 1 || btf__find_by_name_kind(btf, argv[3], BTF_KIND_STRUCT) >= 0) {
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
	integer = btf__add_int(btf, "__ebpfos_added_unsigned", bytes, 0);
	newer = integer < 0 ? integer : btf__add_struct(btf, argv[3], size);
	if (newer < 0) goto failed;
	for (i = 0; i < nfields; i++)
		if (btf__add_field(btf, fields[i].name, fields[i].type,
				   fields[i].offset, fields[i].bit_size) < 0) goto failed;
	if (btf__add_field(btf, argv[4], integer, offset * 8, 0) < 0) goto failed;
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
