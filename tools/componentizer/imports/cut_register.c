// SPDX-License-Identifier: GPL-2.0-only
/* Generate one stock kfunc set for exact-image, zero-argument scalar imports. */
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
};

static int by_name(const void *left, const void *right)
{
	return strcmp(((const struct import *)left)->name,
		      ((const struct import *)right)->name);
}

static const struct btf_type *plain(const struct btf *btf, unsigned id)
{
	const struct btf_type *type = btf__type_by_id(btf, id);
	while (type && (btf_is_typedef(type) || btf_is_const(type) ||
		       btf_is_volatile(type) || btf_is_restrict(type) ||
		       btf_is_type_tag(type)))
		type = btf__type_by_id(btf, type->type);
	return type;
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
	struct btf *btf;
	FILE *manifest, *output, *report;
	char *line = NULL;
	size_t line_size = 0;
	char *end;
	unsigned long max_entries;
	if (argc != 6) {
		fprintf(stderr, "usage: %s vmlinux bindings.tsv output.inc report.tsv max_entries\n", argv[0]);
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
	for (unsigned id = 1; id < btf__type_cnt(btf); id++) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		struct import key, *match;
		if (!type || !btf_is_func(type)) continue;
		key.name = (char *)btf__name_by_offset(btf, type->name_off);
		match = bsearch(&key, imports, unique, sizeof(*imports), by_name);
		if (match) { match->btf_id = id; match->btf_matches++; }
	}
	fprintf(report, "symbol\tsites\tbtf_id\tstatus\n");
	fprintf(output, "/* Generated from exact-image cut bindings and BTF. */\n"
		"BTF_KFUNCS_START(ebpfos_cut_scalar_ids)\n");
	for (size_t i = 0; i < unique; i++) {
		const struct btf_type *function, *proto, *result;
		int width;
		const char *status = "eligible";
		if (imports[i].btf_matches != 1) status = "ambiguous_or_missing_btf";
		function = btf__type_by_id(btf, imports[i].btf_id);
		proto = function ? btf__type_by_id(btf, function->type) : NULL;
		result = proto ? plain(btf, proto->type) : NULL;
		width = proto ? btf__resolve_size(btf, proto->type) : -1;
		if (!strcmp(status, "eligible") &&
		    (!proto || !btf_is_func_proto(proto) || btf_vlen(proto) ||
		     !result || !(btf_is_int(result) || btf_is_enum(result) ||
		                  btf_is_enum64(result)) ||
		     width < 1 || width > 8))
			status = "needs_effect_contract";
		if (!strcmp(status, "eligible") && admitted == max_entries)
			status = "deferred_capacity";
		fprintf(report, "%s\t%u\t%u\t%s\n", imports[i].name,
			imports[i].sites, imports[i].btf_id, status);
		if (strcmp(status, "eligible")) continue;
		fprintf(output, "BTF_ID_FLAGS(func, %s, KF_SLEEPABLE)\n",
			imports[i].name);
		admitted++;
	}
	fprintf(output, "BTF_KFUNCS_END(ebpfos_cut_scalar_ids)\n\n"
		"static int ebpfos_cut_scalar_filter(const struct bpf_prog *prog, u32 id)\n"
		"{\n\tif (!btf_id_set8_contains(&ebpfos_cut_scalar_ids, id))\n"
		"\t\treturn 0;\n\treturn !prog || !prog->aux ||\n"
		"\t       !prog->aux->ebpfos_component ||\n"
		"\t       prog->type != BPF_PROG_TYPE_SYSCALL || !prog->sleepable;\n}\n"
		"static const struct btf_kfunc_id_set ebpfos_cut_scalar_set = {\n"
		"\t.owner = THIS_MODULE,\n\t.set = &ebpfos_cut_scalar_ids,\n"
		"\t.filter = ebpfos_cut_scalar_filter,\n};\n"
		"static int __init ebpfos_cut_scalar_init(void)\n"
		"{\n\treturn register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,\n"
		"\t\t\t\t\t &ebpfos_cut_scalar_set);\n}\n"
		"late_initcall(ebpfos_cut_scalar_init);\n");
	fprintf(stderr, "imports=%zu registered_zero_arg_scalar=%zu\n",
		unique, admitted);
	for (size_t i = 0; i < unique; i++) free(imports[i].name);
	free(imports); free(line); btf__free(btf);
	fclose(manifest); fclose(output); fclose(report);
	return 0;
}
