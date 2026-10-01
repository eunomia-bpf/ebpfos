/* SPDX-License-Identifier: GPL-2.0 */
/* BTF-driven arena schema generator. No C declarations of donor objects. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct field {
	char name[128];
	unsigned int offset, size, kind, child, count_offset, count_size;
	unsigned int arena_offset, arena_size, arena_count_offset, arena_count_size;
};
struct object {
	const char *name;
	unsigned int id, size, arena_size, nfields;
	struct field fields[128];
};
static struct btf *btf;
static struct object objects[8];
static unsigned int nobjects;

static const struct btf_type *resolve(unsigned int *id)
{
	int resolved = btf__resolve_type(btf, *id);
	if (resolved < 0) return NULL;
	*id = resolved;
	return btf__type_by_id(btf, *id);
}

static unsigned int size_of(unsigned int id)
{
	long long size = btf__resolve_size(btf, id);
	return size > 0 && size < 1 << 20 ? size : 0;
}

static int owned(const char *name)
{
	unsigned int i;
	for (i = 0; i < nobjects; i++)
		if (!strcmp(name, objects[i].name)) return (int)i;
	return -1;
}

static int add(struct object *obj, const char *name, unsigned int off,
	       unsigned int size, unsigned int kind, unsigned int child)
{
	struct field *f;
	if (obj->nfields == 128 || strlen(name) >= sizeof(obj->fields[0].name))
		return -E2BIG;
	f = &obj->fields[obj->nfields++];
	memset(f, 0, sizeof(*f));
	strcpy(f->name, name);
	f->offset = off;
	f->size = size;
	f->arena_offset = off;
	f->arena_size = size;
	f->kind = kind;
	f->child = child;
	return 0;
}

static int scan(struct object *obj, unsigned int id, const char *prefix,
		unsigned int base, unsigned int depth)
{
	const struct btf_type *type;
	const struct btf_member *members;
	unsigned int i;
	if (depth > 8) return -E2BIG;
	type = resolve(&id);
	if (!type || !btf_is_composite(type)) return -EINVAL;
	members = btf_members(type);
	for (i = 0; i < btf_vlen(type); i++) {
		unsigned int field_id = members[i].type, off, size, kind = 0;
		const struct btf_type *field_type;
		const char *name = btf__name_by_offset(btf, members[i].name_off);
		const char *type_name;
		char path[128];
		int child = -1, rc;
		if (snprintf(path, sizeof(path), "%s%s%s", prefix,
			     *prefix && *name ? "." : "", name) >= (int)sizeof(path))
			return -E2BIG;
		off = btf_member_bit_offset(type, i);
		if (off & 7 || btf_member_bitfield_size(type, i))
			return add(obj, path, base + off / 8, 1, 6, 0);
		off = base + off / 8;
		field_type = resolve(&field_id);
		if (!field_type) return -EINVAL;
		type_name = btf__name_by_offset(btf, field_type->name_off);
		size = size_of(field_id);
		if (btf_is_ptr(field_type)) {
			unsigned int pointee = field_type->type;
			const struct btf_type *target = resolve(&pointee);
			if (target)
				child = owned(btf__name_by_offset(btf, target->name_off));
			kind = child >= 0 ? 1 : 2;
			size = sizeof(void *);
		} else if (btf_is_array(field_type)) {
			const struct btf_array *arr = btf_array(field_type);
			unsigned int elem = arr->type, j, elem_size = size_of(elem);
			const struct btf_type *element = resolve(&elem);
			if (element && btf_is_ptr(element)) {
				for (j = 0; j < arr->nelems; j++) {
					char indexed[128];
					if (snprintf(indexed, sizeof(indexed), "%s[%u]", path, j)
					    >= (int)sizeof(indexed)) return -E2BIG;
					rc = add(obj, indexed, off + j * elem_size,
						 elem_size, 2, 0);
					if (rc) return rc;
				}
				continue;
			}
			kind = 0;
		} else if (btf_is_union(field_type)) {
			kind = 0; /* whole tagged storage; discriminator is a peer */
		} else if (btf_is_struct(field_type)) {
			if (strstr(type_name, "spinlock") || !strcmp(type_name, "mutex") ||
			    !strcmp(type_name, "rw_semaphore")) kind = 3;
			else if (!strcmp(type_name, "list_head") ||
				 !strcmp(type_name, "hlist_node") ||
				 !strcmp(type_name, "rb_node")) kind = 4;
			else if (!strcmp(type_name, "kref") ||
				 !strcmp(type_name, "refcount_struct")) kind = 5;
			else if (!strcmp(type_name, "xarray")) kind = 8;
			else if (!strcmp(type_name, "rb_root")) kind = 6;
			else {
				rc = scan(obj, field_id, path, off, depth + 1);
				if (rc) return rc;
				continue;
			}
		} else if (!btf_is_int(field_type) && !btf_is_any_enum(field_type))
			kind = 6;
		if (!size) return -EINVAL;
		rc = add(obj, path, off, size, kind, child < 0 ? 0 : child);
		if (rc) return rc;
	}
	return 0;
}

static int cardinality(const char *rules)
{
	FILE *in = fopen(rules, "r");
	char line[256], object[80], pointer[80], count[80];
	unsigned int i, j, k;
	if (!in) return -errno;
	while (fgets(line, sizeof(line), in)) {
		int applied = 0;
		if (*line == '#' || sscanf(line, "%79s %79s %79s", object,
						pointer, count) != 3) continue;
		if (!strcmp(object, "zero")) {
			for (i = 0; i < nobjects; i++)
				if (!strcmp(objects[i].name, pointer))
					for (j = 0; j < objects[i].nfields; j++)
						if (!strcmp(objects[i].fields[j].name, count)) {
							objects[i].fields[j].kind = 7;
							applied = 1;
						}
			if (!applied && owned(pointer) >= 0) return -EINVAL;
			continue;
		}
		for (i = 0; i < nobjects; i++) {
			if (strcmp(objects[i].name, object)) continue;
			for (j = 0; j < objects[i].nfields; j++) {
				struct field *p = &objects[i].fields[j];
				if (strcmp(p->name, pointer)) continue;
				if (p->kind != 1) return -EINVAL;
				applied = 1;
				for (k = 0; k < objects[i].nfields; k++) {
					struct field *c = &objects[i].fields[k];
					if (!strcmp(c->name, count) && c->kind == 0) {
						p->count_offset = c->offset;
						p->count_size = c->size;
						p->arena_count_offset = c->offset;
						p->arena_count_size = c->size;
						break;
					}
				}
				if (k == objects[i].nfields) return -EINVAL;
			}
		}
		if (!applied && owned(object) >= 0) return -EINVAL;
	}
	fclose(in);
	return 0;
}

static int quiesce(const char *path, const char *out_path)
{
	FILE *in = fopen(path, "r"), *out;
	char line[2048];
	unsigned int i;
	int seen[8] = {};
	int active[8] = {};
	if (!in) return -errno;
	out = fopen(out_path, "w");
	if (!out) { fclose(in); return -errno; }
	fputs("# Generated from E2 synchronization evidence; unresolved means no safe cutover.\n", out);
	while (fgets(line, sizeof(line), in)) {
		if (!strncmp(line, "  ", 2) && line[2] != ' ' &&
		    strchr(line + 2, ':')) {
			memset(active, 0, sizeof(active));
			continue;
		}
		if (strstr(line, "owned_structs:")) {
			for (i = 0; i < nobjects; i++)
				active[i] = strstr(line, objects[i].name) != NULL;
			continue;
		}
		for (i = 0; i < nobjects; i++)
			if (active[i]) {
				if (strstr(line, "gate:") || strstr(line, "drain:") ||
				    strstr(line, "pins:") || strstr(line, "locks:") ||
				    strstr(line, "snapshot:") || strstr(line, "unresolved:"))
					fprintf(out, "%s %s", objects[i].name,
						line + 6), seen[i] = 1;
			}
	}
	for (i = 0; i < nobjects; i++)
		if (!seen[i])
			fprintf(out, "%s unresolved: no E2 synchronization/lifetime evidence; cutover forbidden.\n",
				objects[i].name);
	fclose(out);
	fclose(in);
	return 0;
}

static int validate_arena(const char *paths)
{
	struct btf *native = btf, *candidate;
	char *list = strdup(paths), *save, *path;
	unsigned int checked = 0, i, j;
	int rc = -EINVAL;
	if (!list) return -ENOMEM;
	for (path = strtok_r(list, ":", &save); path;
	     path = strtok_r(NULL, ":", &save)) {
		candidate = btf__parse(path, NULL);
		if (libbpf_get_error(candidate)) {
			fprintf(stderr, "cannot parse arena BTF: %s\n", path);
			goto out;
		}
		btf = candidate;
		for (i = 0; i < nobjects; i++) {
			struct object target = {.name = objects[i].name};
			int id;
			if (checked & (1u << i)) continue;
			id = btf__find_by_name_kind(candidate, target.name,
						   BTF_KIND_STRUCT);
			if (id < 0) continue;
			target.id = id;
			target.size = size_of(id);
			if (scan(&target, id, "", 0, 0) ||
			    target.nfields != objects[i].nfields) {
				fprintf(stderr, "arena layout differs: %s (%s)\n",
					target.name, path);
				btf__free(candidate);
				goto out;
			}
			for (j = 0; j < target.nfields; j++) {
				const struct field *a = &objects[i].fields[j],
					*b = &target.fields[j];
				if (strcmp(a->name, b->name) || a->child != b->child ||
				    (a->kind != b->kind &&
				     !(a->kind == 7 && b->kind == 0)) ||
				    (a->kind != 3 && a->size != b->size)) {
					fprintf(stderr, "arena field differs: %s.%s (%s)\n",
						objects[i].name, a->name, path);
					btf__free(candidate);
					goto out;
				}
				objects[i].fields[j].arena_offset = b->offset;
				objects[i].fields[j].arena_size = b->size;
			}
			for (j = 0; j < target.nfields; j++) {
				struct field *a = &objects[i].fields[j];
				unsigned int k;
				if (!a->count_size) continue;
				for (k = 0; k < objects[i].nfields; k++)
					if (objects[i].fields[k].offset == a->count_offset &&
					    objects[i].fields[k].size == a->count_size)
						break;
				if (k == objects[i].nfields) {
					btf__free(candidate);
					goto out;
				}
				a->arena_count_offset = target.fields[k].offset;
				a->arena_count_size = target.fields[k].size;
			}
			objects[i].arena_size = target.size;
			checked |= 1u << i;
		}
		btf__free(candidate);
	}
	if (checked != ((1u << nobjects) - 1)) {
		fprintf(stderr, "arena BTF lacks %u requested object layouts\n",
			nobjects - __builtin_popcount(checked));
		for (i = 0; i < nobjects; i++)
			if (!(checked & (1u << i)))
				fprintf(stderr, "  %s\n", objects[i].name);
		goto out;
	}
	rc = 0;
out:
	btf = native;
	free(list);
	return rc;
}

int main(int argc, char **argv)
{
	FILE *out;
	struct btf *base = NULL;
	const char *base_path;
	unsigned int i, j;
	int rc;
	static const char *kind[] = { "GM_SCALAR", "GM_OWNED", "GM_FOREIGN",
		"GM_LOCK", "GM_LINK", "GM_REF", "GM_UNSUPPORTED",
		"GM_ZERO", "GM_XARRAY" };
	if (argc < 7) {
		fprintf(stderr, "usage: %s BTF rules.tsv sync-cutover.yaml schema.h quiesce.txt TYPE...\n", argv[0]);
		return 2;
	}
	base_path = getenv("G_BASE_BTF");
	if (base_path) {
		base = btf__parse(base_path, NULL);
		if (libbpf_get_error(base)) { perror("base BTF"); return 1; }
		btf = btf__parse_elf_split(argv[1], base);
	} else {
		btf = btf__parse(argv[1], NULL);
	}
	if (libbpf_get_error(btf)) { perror("BTF"); return 1; }
	nobjects = argc - 6;
	if (nobjects > 8) return 2;
	for (i = 0; i < nobjects; i++) {
		objects[i].name = argv[i + 6];
		rc = btf__find_by_name_kind(btf, objects[i].name, BTF_KIND_STRUCT);
		if (rc < 0) { fprintf(stderr, "missing BTF struct %s\n", objects[i].name); return 1; }
		objects[i].id = rc;
		objects[i].size = size_of(rc);
		objects[i].arena_size = objects[i].size;
	}
	for (i = 0; i < nobjects; i++) {
		rc = scan(&objects[i], objects[i].id, "", 0, 0);
		if (rc) { fprintf(stderr, "scan %s: %d\n", objects[i].name, rc); return 1; }
	}
	if (cardinality(argv[2]) || quiesce(argv[3], argv[5])) return 1;
	if (getenv("G_ARENA_BTF") && validate_arena(getenv("G_ARENA_BTF")))
		return 1;
	out = fopen(argv[4], "w");
	if (!out) { perror(argv[4]); return 1; }
	fputs("/* Generated from BTF; do not edit. */\n#include \"schema.h\"\n", out);
	for (i = 0; i < nobjects; i++) {
		fprintf(out, "static const struct gm_field gm_fields_%u[] = {\n", i);
		for (j = 0; j < objects[i].nfields; j++) {
			struct field *f = &objects[i].fields[j];
			fprintf(out, "  {\"%s\", %u, %u, %s, %u, %u, %u, %u, %u, %u, %u},\n",
				f->name, f->offset, f->size, kind[f->kind], f->child,
				f->count_offset, f->count_size,
				f->arena_offset, f->arena_size,
				f->arena_count_offset, f->arena_count_size);
		}
		fputs("};\n", out);
	}
	fputs("static const struct gm_type gm_types[] = {\n", out);
	for (i = 0; i < nobjects; i++)
		fprintf(out, "  {\"%s\", %u, %u, gm_fields_%u, %u},\n",
			objects[i].name, objects[i].size, objects[i].arena_size,
			i, objects[i].nfields);
	fputs("};\n#define GM_NTYPES (sizeof(gm_types) / sizeof(gm_types[0]))\n", out);
	fclose(out);
	btf__free(btf);
	btf__free(base);
	return 0;
}
