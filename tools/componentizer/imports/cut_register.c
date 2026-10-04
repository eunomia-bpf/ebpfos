// SPDX-License-Identifier: GPL-2.0-only
/* Generate one stock kfunc set from exact-image import prototypes. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct import {
	char *name;
	unsigned sites;
	unsigned btf_id;
	unsigned btf_matches;
	unsigned admitted_roots;
	unsigned denied_roots;
	const char *status;
	unsigned flags;
};

enum {
	RETURN_RCU = 1,
	ARGUMENT_RCU = 2,
};

static int by_name(const void *left, const void *right)
{
	return strcmp(((const struct import *)left)->name,
		      ((const struct import *)right)->name);
}

static const struct btf_type *qualified(const struct btf *btf, unsigned id,
					bool *is_const, bool *is_rcu,
					bool *is_foreign)
{
	const struct btf_type *type = btf__type_by_id(btf, id);
	while (type && (btf_is_typedef(type) || btf_is_const(type) ||
		       btf_is_volatile(type) || btf_is_restrict(type) ||
		       btf_is_type_tag(type))) {
		if (btf_is_const(type)) *is_const = true;
		if (btf_is_type_tag(type)) {
			const char *tag = btf__name_by_offset(btf, type->name_off);
			if (!strcmp(tag, "rcu")) *is_rcu = true;
			else *is_foreign = true;
		}
		type = btf__type_by_id(btf, type->type);
	}
	return type;
}

static bool suffix(const char *name, const char *ending)
{
	size_t length = strlen(name), tail = strlen(ending);
	return length >= tail && !strcmp(name + length - tail, ending);
}

static bool sized_argument(const struct btf *btf,
			   const struct btf_type *proto, unsigned index)
{
	const struct btf_param *args = btf_params(proto);
	const struct btf_type *size;
	bool is_const = false, is_rcu = false, is_foreign = false;
	const char *name;
	int width;
	if (index + 1 >= btf_vlen(proto)) return false;
	name = btf__name_by_offset(btf, args[index + 1].name_off);
	if (!name || (!suffix(name, "__sz") && !suffix(name, "__szk")))
		return false;
	size = qualified(btf, args[index + 1].type, &is_const, &is_rcu,
			 &is_foreign);
	width = btf__resolve_size(btf, args[index + 1].type);
	return size && !is_foreign && !is_rcu &&
		(btf_is_int(size) || btf_is_enum(size) || btf_is_enum64(size)) &&
		width >= 1 && width <= 8;
}

static bool bounded_buffer(const struct btf *btf,
			   const struct btf_type *proto, unsigned index,
			   const struct btf_type *pointer,
			   const struct btf_type *pointee)
{
	const struct btf_param *args = btf_params(proto);
	const char *name = btf__name_by_offset(btf, args[index].name_off);
	if (!(btf_is_int(pointee) || btf_is_enum(pointee) ||
	      btf_is_void(pointee))) return false;
	/* One scalar pointee does not bound an array or string read. */
	if (sized_argument(btf, proto, index)) return true;
	return name && suffix(name, "__str") && btf_is_int(pointee) &&
		btf__resolve_size(btf, pointer->type) == 1;
}

static const char *classify(const struct btf *btf, const struct btf_type *proto,
			    bool pointer_tags_present, unsigned *flags)
{
	const struct btf_type *result;
	bool is_const = false, is_rcu = false, is_foreign = false;
	int width;
	if (!proto || !btf_is_func_proto(proto)) return "invalid_proto";
	if (btf_vlen(proto) > 5) return "wide_abi";
	result = qualified(btf, proto->type, &is_const, &is_rcu, &is_foreign);
	if (!result || is_foreign) return "foreign_pointer";
	if (btf_is_ptr(result)) {
		if (!pointer_tags_present) return "missing_pointer_tags";
		const struct btf_type *pointee = qualified(btf, result->type,
					&is_const, &is_rcu, &is_foreign);
		if (!pointee || is_foreign) return "foreign_pointer";
		if (!is_rcu || !btf_is_struct(pointee))
			return "pointer_return_needs_lifetime";
		*flags |= RETURN_RCU; /* Emit KF_RET_NULL | KF_RCU_PROTECTED. */
	} else if (!proto->type || !(btf_is_int(result) ||
				      btf_is_enum(result) ||
				      btf_is_enum64(result)))
		return "unsupported_return";
	if (proto->type && !btf_is_ptr(result)) {
		width = btf__resolve_size(btf, proto->type);
		if (width < 1 || width > 8) return "unsupported_return";
	}
	const struct btf_param *args = btf_params(proto);
	for (unsigned i = 0; i < btf_vlen(proto); i++) {
		const struct btf_type *arg;
		is_const = is_rcu = is_foreign = false;
		arg = qualified(btf, args[i].type, &is_const, &is_rcu,
				&is_foreign);
		if (!arg || is_foreign) return "foreign_pointer";
		if (btf_is_ptr(arg)) {
			bool pointer_rcu = is_rcu;
			if (!pointer_tags_present) return "missing_pointer_tags";
			is_const = is_rcu = false;
			const struct btf_type *pointee = qualified(btf, arg->type,
						&is_const, &is_rcu, &is_foreign);
			pointer_rcu |= is_rcu;
			if (!pointee || is_foreign ||
			    (pointer_rcu && !btf_is_struct(pointee)))
				return "foreign_pointer";
			/* A mutable pointer can transfer a ref or lock state, which
			 * a prototype alone cannot describe to the verifier. */
			if (!is_const) return "mutable_pointer_needs_effect";
			if (btf_is_struct(pointee)) {
				if (pointer_rcu) *flags |= ARGUMENT_RCU;
			} else if (!bounded_buffer(btf, proto, i, arg, pointee)) {
				return "pointer_needs_size_or_type";
			}
		} else {
			if (is_rcu) return "foreign_pointer";
			width = btf__resolve_size(btf, args[i].type);
			if (!(btf_is_int(arg) || btf_is_enum(arg) ||
			      btf_is_enum64(arg)) || width < 1 || width > 8)
				return "unsupported_argument";
		}
	}
	return "eligible";
}

static int by_priority(const void *left, const void *right)
{
	const struct import *a = left, *b = right;
	if (a->admitted_roots != b->admitted_roots)
		return a->admitted_roots < b->admitted_roots ? 1 : -1;
	if (a->denied_roots != b->denied_roots)
		return a->denied_roots < b->denied_roots ? 1 : -1;
	if (a->sites != b->sites) return a->sites < b->sites ? 1 : -1;
	return strcmp(a->name, b->name);
}

static int identifier(const char *name)
{
	if (!name[0] || !(isalpha((unsigned char)name[0]) || name[0] == '_'))
		return 0;
	for (const unsigned char *p = (const unsigned char *)name + 1; *p; p++)
		if (!(isalnum(*p) || *p == '_')) return 0;
	return 1;
}

int main(int argc, char **argv)
{
	struct import *imports = NULL;
	size_t count = 0, capacity = 0, admitted = 0;
	bool pointer_tags_present = false;
	struct btf *btf;
	FILE *manifest, *output, *report;
	char *line = NULL;
	size_t line_size = 0;
	char *end;
	unsigned long max_entries;
	if (argc != 6 && argc != 7) {
		fprintf(stderr, "usage: %s vmlinux bindings.tsv output.inc report.tsv max_entries [priority.tsv]\n", argv[0]);
		return 2;
	}
	max_entries = strtoul(argv[5], &end, 10);
	if (!*argv[5] || *end || !max_entries || max_entries > 256) return 2;
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf)) return 1;
	manifest = fopen(argv[2], "r");
	output = fopen(argv[3], "w");
	report = fopen(argv[4], "w");
	if (!manifest || !output || !report || getline(&line, &line_size, manifest) < 0)
		return 1;
	while (getline(&line, &line_size, manifest) >= 0) {
		char *save = NULL, *name, *binding;
		strtok_r(line, "\t", &save);
		name = strtok_r(NULL, "\t", &save);
		binding = strtok_r(NULL, "\t\r\n", &save);
		if (!name || !binding || strcmp(binding, "native_candidate") ||
		    !identifier(name)) continue;
		if (count == capacity) {
			capacity = capacity ? capacity * 2 : 128;
			imports = realloc(imports, capacity * sizeof(*imports));
			if (!imports) return 1;
		}
		imports[count++] = (struct import){ .name = strdup(name), .sites = 1 };
	}
	qsort(imports, count, sizeof(*imports), by_name);
	size_t unique = 0;
	for (size_t i = 0; i < count; i++) {
		if (unique && !strcmp(imports[unique - 1].name, imports[i].name)) {
			imports[unique - 1].sites++;
			free(imports[i].name);
		} else {
			imports[unique++] = imports[i];
		}
	}
	if (argc == 7) {
		FILE *priority = fopen(argv[6], "r");
		if (!priority || getline(&line, &line_size, priority) < 0)
			return 1;
		while (getline(&line, &line_size, priority) >= 0) {
			char *save = NULL, *name = strtok_r(line, "\t", &save);
			char *admitted = strtok_r(NULL, "\t", &save);
			char *denied = strtok_r(NULL, "\t\r\n", &save);
			struct import key, *match;
			if (!name || !admitted || !denied) return 1;
			key.name = name;
			match = bsearch(&key, imports, unique, sizeof(*imports), by_name);
			if (!match) continue;
			match->admitted_roots = strtoul(admitted, NULL, 10);
			match->denied_roots = strtoul(denied, NULL, 10);
		}
		fclose(priority);
	}
	for (unsigned id = 1; id < btf__type_cnt(btf); id++) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		struct import key, *match;
		if (type && btf_is_type_tag(type)) pointer_tags_present = true;
		if (!type || !btf_is_func(type)) continue;
		key.name = (char *)btf__name_by_offset(btf, type->name_off);
		match = bsearch(&key, imports, unique, sizeof(*imports), by_name);
		if (match) { match->btf_id = id; match->btf_matches++; }
	}
	/* Select by observed cut sites within the kernel's existing per-hook
	 * capacity; a single set does not increase that capacity. */
	for (size_t i = 0; i < unique; i++) {
		const struct btf_type *function = btf__type_by_id(btf, imports[i].btf_id);
		const struct btf_type *proto = function ? btf__type_by_id(btf, function->type) : NULL;
		imports[i].status = imports[i].btf_matches == 1 ?
			classify(btf, proto, pointer_tags_present,
				 &imports[i].flags) : "ambiguous_or_missing_btf";
	}
	qsort(imports, unique, sizeof(*imports), by_priority);
	fprintf(report, "symbol\tsites\tbtf_id\tstatus\tflags\tadmitted_roots\tdenied_roots\n");
	fprintf(output, "/* Generated from exact-image cut bindings and BTF. */\n");
	for (size_t i = 0; i < unique; i++) {
		const char *status = imports[i].status;
		if (!strcmp(status, "eligible") && admitted == max_entries)
			status = "deferred_capacity";
		fprintf(report, "%s\t%u\t%u\t%s\t%u\t%u\t%u\n", imports[i].name,
			imports[i].sites, imports[i].btf_id, status, imports[i].flags,
			imports[i].admitted_roots, imports[i].denied_roots);
		if (strcmp(status, "eligible")) continue;
		fprintf(output, "BTF_ID_FLAGS(func, %s, KF_SLEEPABLE%s%s)\n",
			imports[i].name, imports[i].flags & RETURN_RCU ?
			" | KF_RET_NULL | KF_RCU_PROTECTED" : "",
			imports[i].flags & ARGUMENT_RCU ? " | KF_RCU" : "");
		admitted++;
	}
	fprintf(stderr, "imports=%zu registered_typed=%zu\n",
		unique, admitted);
	for (size_t i = 0; i < unique; i++) free(imports[i].name);
	free(imports); free(line); btf__free(btf);
	fclose(manifest); fclose(output); fclose(report);
	return 0;
}
