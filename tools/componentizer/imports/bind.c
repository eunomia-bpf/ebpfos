// SPDX-License-Identifier: GPL-2.0
/* Emit reference kfuncs only for cleanup-backed, BTF-compatible get/put pairs. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <stdbool.h>

struct text { char bytes[1024]; size_t used; bool overflow; };

static void print_decl(void *context, const char *format, va_list args)
{
	struct text *out = context;
	int n;
	if (out->overflow) return;
	n = vsnprintf(out->bytes + out->used, sizeof(out->bytes) - out->used,
		      format, args);
	if (n < 0 || (size_t)n >= sizeof(out->bytes) - out->used)
		out->overflow = true;
	else
		out->used += n;
}

static int declaration(const struct btf *btf, int id, const char *name,
		       char *out, size_t capacity)
{
	struct text text = {};
	struct btf_dump *dump = btf_dump__new(btf, print_decl, &text, NULL);
	struct btf_dump_emit_type_decl_opts options = {
		.sz = sizeof(options), .field_name = name,
	};
	int err;
	if (libbpf_get_error(dump)) return -1;
	err = btf_dump__emit_type_decl(dump, id, &options);
	btf_dump__free(dump);
	if (err || text.overflow || text.used >= capacity) return -1;
	memcpy(out, text.bytes, text.used + 1);
	return 0;
}

static const struct btf_type *plain(const struct btf *btf, int id)
{
	const struct btf_type *type = btf__type_by_id(btf, id);
	while (type && (btf_is_typedef(type) || btf_is_const(type) ||
		       btf_is_volatile(type) || btf_is_restrict(type) ||
		       btf_is_type_tag(type)))
		type = btf__type_by_id(btf, type->type);
	return type;
}

static const struct btf_type *prototype(const struct btf *btf,
					const char *name)
{
	int id = btf__find_by_name_kind(btf, name, BTF_KIND_FUNC);
	const struct btf_type *func;
	if (id < 0) return NULL;
	func = btf__type_by_id(btf, id);
	return btf__type_by_id(btf, func->type);
}

static bool same_struct_pointer(const struct btf *btf, int left, int right)
{
	const struct btf_type *a = plain(btf, left), *b = plain(btf, right);
	const struct btf_type *at, *bt;
	if (!a || !b || !btf_is_ptr(a) || !btf_is_ptr(b)) return false;
	at = plain(btf, a->type);
	bt = plain(btf, b->type);
	return at && bt && btf_is_struct(at) && btf_is_struct(bt) &&
	       !strcmp(btf__name_by_offset(btf, at->name_off),
		       btf__name_by_offset(btf, bt->name_off));
}

static bool scalar(const struct btf *btf, int id)
{
	const struct btf_type *type = plain(btf, id);
	return type && (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type));
}

static bool get_name(const char *release, char *name, size_t size)
{
	const char *put = strstr(release, "put");
	if (!put || strlen(release) + 1 > size) return false;
	strcpy(name, release);
	memcpy(name + (put - release), "get", 3);
	return true;
}

static bool valid_pair(const struct btf *btf, const char *get,
		       const char *put, char args[5][256], char *result,
		       char *release_arg, int *count)
{
	const struct btf_type *acquire = prototype(btf, get);
	const struct btf_type *release = prototype(btf, put);
	const struct btf_param *params;
	if (!acquire || !release || !btf_is_func_proto(acquire) ||
	    !btf_is_func_proto(release) || btf_vlen(acquire) > 5 ||
	    btf_vlen(release) != 1 || release->type ||
	    !same_struct_pointer(btf, acquire->type,
				btf_params(release)[0].type)) return false;
	params = btf_params(acquire);
	for (int i = 0; i < btf_vlen(acquire); i++) {
		char label[16];
		if (!scalar(btf, params[i].type)) return false;
		snprintf(label, sizeof(label), "arg%d", i);
		if (declaration(btf, params[i].type, label, args[i], 256)) return false;
	}
	if (declaration(btf, acquire->type, "", result, 256) ||
	    declaration(btf, btf_params(release)[0].type, "arg0",
			release_arg, 256)) return false;
	*count = btf_vlen(acquire);
	return true;
}

struct pair { char get[128], put[128]; };
struct lock_fact { char name[128], acquire[64], release[64]; };

static bool unlock_name(const char *acquire, char *name, size_t size)
{
	const char *lock = strstr(acquire, "lock");
	if (!lock || strlen(acquire) + 16 >= size) return false;
	snprintf(name, size, "%.*sunlock%s", (int)(lock - acquire),
		 acquire, lock + 4);
	char *save = strstr(name, "irqsave");
	if (save && !save[7]) strcpy(save, "irqrestore");
	return true;
}

int main(int argc, char **argv)
{
	struct btf *btf;
	FILE *facts, *bindings, *out, *report;
	struct pair pairs[128];
	struct lock_fact locks[128];
	char imported[2048][128], row[1024];
	int nimports = 0, npairs = 0, nlocks = 0;
	FILE *lock_report;
	if (argc != 7) {
		fprintf(stderr, "usage: %s vmlinux bindings.tsv semantics.tsv output.c pairs.tsv locks.tsv\n", argv[0]);
		return 2;
	}
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf)) return 1;
	bindings = fopen(argv[2], "r");
	facts = fopen(argv[3], "r");
	out = fopen(argv[4], "w");
	report = fopen(argv[5], "w");
	lock_report = fopen(argv[6], "w");
	if (!bindings || !facts || !out || !report || !lock_report) {
		perror("open"); return 1;
	}
	if (!fgets(row, sizeof(row), bindings)) return 1;
	while (fgets(row, sizeof(row), bindings)) {
		char *cursor = row, *unit = strsep(&cursor, "\t");
		char *name = strsep(&cursor, "\t");
		bool found = false;
		(void)unit;
		if (!name || strlen(name) >= sizeof(imported[0])) continue;
		for (int i = 0; i < nimports; i++)
			if (!strcmp(imported[i], name)) found = true;
		if (!found && nimports < 2048) strcpy(imported[nimports++], name);
	}
	fprintf(out, "/* Generated from kernel BTF and Clang cleanup AST. */\n"
		"#include <linux/bpf.h>\n#include <linux/btf.h>\n"
		"#include <linux/btf_ids.h>\n#include <linux/init.h>\n"
		"#include <linux/module.h>\n#include <linux/types.h>\n\n"
		"__bpf_kfunc_start_defs();\n");
	fprintf(report, "get\tput\tresult\n");
	if (!fgets(row, sizeof(row), facts)) return 1;
	while (fgets(row, sizeof(row), facts)) {
		char *cursor = row, *name = strsep(&cursor, "\t");
		char *acquire = strsep(&cursor, "\t");
		char *release = strsep(&cursor, "\t");
		char *require = strsep(&cursor, "\t");
		char *cleanup = strsep(&cursor, "\t\r\n");
		char get[128], args[5][256], result[256], release_arg[256];
		int count = 0;
		bool imported_get = false, imported_put = false;
		(void)require;
		if (name && acquire && release && (*acquire || *release) &&
		    nlocks < 128 && strlen(name) < sizeof(locks[0].name) &&
		    strlen(acquire) < sizeof(locks[0].acquire) &&
		    strlen(release) < sizeof(locks[0].release)) {
			strcpy(locks[nlocks].name, name);
			strcpy(locks[nlocks].acquire, acquire);
			strcpy(locks[nlocks].release, release);
			nlocks++;
		}
		if (!name || !cleanup || !*cleanup || !get_name(name, get, sizeof(get)))
			continue;
		for (int i = 0; i < nimports; i++) {
			if (!strcmp(imported[i], get)) imported_get = true;
			if (!strcmp(imported[i], name)) imported_put = true;
		}
		if (!imported_get || !imported_put) continue;
		if (!valid_pair(btf, get, name, args, result, release_arg, &count)) {
			fprintf(report, "%s\t%s\tbtf_mismatch\n", get, name);
			continue;
		}
		if (npairs == 128 || strlen(name) >= sizeof(pairs[0].put)) return 1;
		strcpy(pairs[npairs].get, get);
		strcpy(pairs[npairs].put, name);
		npairs++;
		fprintf(report, "%s\t%s\tbound\n", get, name);
		fprintf(out, "extern %s %s(", result, get);
		for (int i = 0; i < count; i++) fprintf(out, "%s%s", i ? ", " : "", args[i]);
		fprintf(out, "%s);\n", count ? "" : "void");
		fprintf(out, "extern void %s(%s);\n", name, release_arg);
		fprintf(out, "__bpf_kfunc %s bpf_ebpfos_import_%s(", result, get);
		for (int i = 0; i < count; i++) fprintf(out, "%s%s", i ? ", " : "", args[i]);
		fprintf(out, "%s)\n{\n\treturn %s(", count ? "" : "void", get);
		for (int i = 0; i < count; i++) fprintf(out, "%sarg%d", i ? ", " : "", i);
		fprintf(out, ");\n}\n");
		fprintf(out, "__bpf_kfunc void bpf_ebpfos_import_%s(%s)\n"
			"{\n\t%s(arg0);\n}\n\n", name, release_arg, name);
	}
	fprintf(lock_report, "acquire\trelease\tstatus\n");
	for (int i = 0; i < nlocks; i++) {
		const struct btf_type *a = prototype(btf, locks[i].name);
		const struct btf_type *b = NULL;
		char unlock[128];
		bool matched = false;
		if (!*locks[i].acquire) continue;
		if (unlock_name(locks[i].name, unlock, sizeof(unlock)))
			for (int j = 0; j < nlocks; j++)
				if (!strcmp(locks[j].name, unlock) &&
				    *locks[j].release) matched = true;
		if (matched) b = prototype(btf, unlock);
		if (!matched || !a || !b || !btf_vlen(a) || !btf_vlen(b) ||
		    !same_struct_pointer(btf, btf_params(a)[0].type,
					btf_params(b)[0].type)) {
			fprintf(lock_report, "%s\t%s\tunmatched\n",
				locks[i].name, matched ? unlock : "");
			continue;
		}
		fprintf(lock_report, "%s\t%s\t%s\n", locks[i].name, unlock,
			btf_vlen(b) > 1 ? "guard_pending_irq_state" :
			"guard_pending_pointer_bridge");
	}
	fprintf(out, "__bpf_kfunc_end_defs();\n\n"
		"BTF_KFUNCS_START(ebpfos_import_ids)\n");
	for (int i = 0; i < npairs; i++) {
		fprintf(out, "BTF_ID_FLAGS(func, bpf_ebpfos_import_%s, "
			"KF_ACQUIRE | KF_RET_NULL | KF_SLEEPABLE)\n", pairs[i].get);
		fprintf(out, "BTF_ID_FLAGS(func, bpf_ebpfos_import_%s, "
			"KF_RELEASE | KF_SLEEPABLE)\n", pairs[i].put);
	}
	fprintf(out, "BTF_KFUNCS_END(ebpfos_import_ids)\n\n"
		"static int ebpfos_import_filter(const struct bpf_prog *prog, u32 id)\n"
		"{\n\tif (!btf_id_set8_contains(&ebpfos_import_ids, id))\n"
		"\t\treturn 0;\n\treturn !prog || !prog->aux ||\n"
		"\t       !prog->aux->ebpfos_component ||\n"
		"\t       prog->type != BPF_PROG_TYPE_SYSCALL || !prog->sleepable;\n}\n"
		"static const struct btf_kfunc_id_set ebpfos_import_set = {\n"
		"\t.owner = THIS_MODULE,\n\t.set = &ebpfos_import_ids,\n"
		"\t.filter = ebpfos_import_filter,\n};\n"
		"static int __init ebpfos_import_init(void)\n"
		"{\n\treturn register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,\n"
		"\t\t\t\t\t &ebpfos_import_set);\n}\n"
		"late_initcall(ebpfos_import_init);\n");
	fclose(bindings); fclose(facts); fclose(out); fclose(report);
	fclose(lock_report);
	btf__free(btf);
	return npairs ? 0 : 1;
}
