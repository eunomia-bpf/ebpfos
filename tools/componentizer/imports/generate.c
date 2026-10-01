// SPDX-License-Identifier: GPL-2.0
/* Discover imports from undefined ELF symbols and render native BTF candidates. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <gelf.h>
#include <libelf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <fcntl.h>
#include <unistd.h>

struct text { char data[4096]; size_t len; bool overflow; };

static void append(void *ctx, const char *fmt, va_list args)
{
	struct text *s = ctx;
	int n;
	if (s->overflow) return;
	n = vsnprintf(s->data + s->len, sizeof(s->data) - s->len, fmt, args);
	if (n < 0 || (size_t)n >= sizeof(s->data) - s->len)
		s->overflow = true;
	else
		s->len += n;
}

static const struct btf_type *plain(const struct btf *btf, int id)
{
	const struct btf_type *t = btf__type_by_id(btf, id);
	while (t && (btf_is_typedef(t) || btf_is_const(t) ||
		      btf_is_volatile(t) || btf_is_restrict(t) || btf_is_type_tag(t)))
		t = btf__type_by_id(btf, t->type);
	return t;
}

static int declaration(const struct btf *btf, int id, const char *name,
		       char *out, size_t capacity)
{
	struct text s = {};
	struct btf_dump *d = btf_dump__new(btf, append, &s, NULL);
	struct btf_dump_emit_type_decl_opts opts = {
		.sz = sizeof(opts), .field_name = name,
	};
	int err;
	if (libbpf_get_error(d)) return -1;
	err = btf_dump__emit_type_decl(d, id, &opts);
	btf_dump__free(d);
	if (err || s.overflow || s.len >= capacity) return -1;
	memcpy(out, s.data, s.len + 1);
	return 0;
}

static bool global_symbol(Elf *elf, const char *name)
{
	Elf_Scn *scn = NULL;
	while ((scn = elf_nextscn(elf, scn))) {
		GElf_Shdr sh;
		Elf_Data *data;
		if (!gelf_getshdr(scn, &sh) ||
		    (sh.sh_type != SHT_SYMTAB && sh.sh_type != SHT_DYNSYM))
			continue;
		data = elf_getdata(scn, NULL);
		for (size_t i = 0; data && i < sh.sh_size / sh.sh_entsize; i++) {
			GElf_Sym sym;
			const char *candidate;
			if (!gelf_getsym(data, i, &sym) || sym.st_shndx == SHN_UNDEF ||
			    GELF_ST_BIND(sym.st_info) == STB_LOCAL) continue;
			candidate = elf_strptr(elf, sh.sh_link, sym.st_name);
			if (candidate && !strcmp(candidate, name)) return true;
		}
	}
	return false;
}

static char seen[2048][256];
static size_t seen_count;

static bool first_wrapper(const char *name)
{
	for (size_t i = 0; i < seen_count; i++)
		if (!strcmp(seen[i], name)) return false;
	if (seen_count == sizeof(seen) / sizeof(seen[0]) || strlen(name) >= sizeof(seen[0]))
		return false;
	strcpy(seen[seen_count++], name);
	return true;
}

static void emit_import(const struct btf *btf, Elf *kernel, const char *unit,
			const char *name, FILE *table, FILE *wrappers)
{
	int id = btf__find_by_name_kind(btf, name, BTF_KIND_FUNC);
	const struct btf_type *func, *proto, *ret;
	const struct btf_param *params;
	char result[512], args[5][512];
	const char *reason = "candidate";
	bool pointers = false;
	if (id < 0) { reason = "no_func_btf"; goto report; }
	func = btf__type_by_id(btf, id);
	proto = btf__type_by_id(btf, func->type);
	if (!proto || !btf_is_func_proto(proto)) { reason = "bad_proto"; goto report; }
	if (!global_symbol(kernel, name)) { reason = "no_global_symbol"; goto report; }
	if (btf_vlen(proto) > 5) { reason = "too_many_args"; goto report; }
	ret = proto->type ? plain(btf, proto->type) : NULL;
	if (ret && !(btf_is_int(ret) || btf_is_enum(ret) ||
		     btf_is_enum64(ret) || btf_is_ptr(ret))) {
		reason = "aggregate_return"; goto report;
	}
	if (ret && btf_is_ptr(ret)) pointers = true;
	if (declaration(btf, proto->type, "", result, sizeof(result))) {
		reason = "unrenderable_return"; goto report;
	}
	params = btf_params(proto);
	for (int i = 0; i < btf_vlen(proto); i++) {
		const struct btf_type *arg = plain(btf, params[i].type);
		char label[16];
		if (!arg || !(btf_is_int(arg) || btf_is_enum(arg) ||
			      btf_is_enum64(arg) || btf_is_ptr(arg))) {
			reason = "aggregate_or_varargs_arg"; goto report;
		}
		if (btf_is_ptr(arg)) pointers = true;
		snprintf(label, sizeof(label), "arg%d", i);
		if (declaration(btf, params[i].type, label,
				args[i], sizeof(args[i]))) {
			reason = "unrenderable_arg"; goto report;
		}
	}
	/* These are candidates, not registered kfuncs. BTF has no effect contract. */
	if (!first_wrapper(name)) goto classify;
	fprintf(wrappers, "/* %s: BTF function id %d; effect contract pending. */\n",
		name, id);
	fprintf(wrappers, "extern %s %s(", result, name);
	for (int i = 0; i < btf_vlen(proto); i++)
		fprintf(wrappers, "%s%s", i ? ", " : "", args[i]);
	fprintf(wrappers, "%s);\n", btf_vlen(proto) ? "" : "void");
	fprintf(wrappers, "%s u_import_%s(", result, name);
	for (int i = 0; i < btf_vlen(proto); i++)
		fprintf(wrappers, "%s%s", i ? ", " : "", args[i]);
	fprintf(wrappers, "%s)\n{\n\t", btf_vlen(proto) ? "" : "void");
	if (proto->type) fprintf(wrappers, "return ");
	fprintf(wrappers, "%s(", name);
	for (int i = 0; i < btf_vlen(proto); i++)
		fprintf(wrappers, "%sarg%d", i ? ", " : "", i);
	fprintf(wrappers, ");\n}\n\n");
classify:
	if (pointers) reason = "needs_pointer_provenance";
	else reason = "needs_effect_contract";
report:
	fprintf(table, "%s\t%s\t%s\t%d\n", unit, name, reason, id < 0 ? 0 : id);
}

static int scan_object(const struct btf *btf, Elf *kernel, const char *unit,
		       const char *path, FILE *table, FILE *wrappers)
{
	Elf *elf;
	Elf_Scn *scn = NULL;
	int fd = open(path, O_RDONLY);
	if (fd < 0) { perror(path); return -1; }
	elf = elf_begin(fd, ELF_C_READ, NULL);
	if (!elf) { fprintf(stderr, "bad ELF: %s\n", path); close(fd); return -1; }
	while ((scn = elf_nextscn(elf, scn))) {
		GElf_Shdr sh;
		Elf_Data *data;
		if (!gelf_getshdr(scn, &sh) || sh.sh_type != SHT_SYMTAB) continue;
		data = elf_getdata(scn, NULL);
		for (size_t i = 0; data && i < sh.sh_size / sh.sh_entsize; i++) {
			GElf_Sym sym;
			const char *name;
			if (!gelf_getsym(data, i, &sym) || sym.st_shndx != SHN_UNDEF ||
			    GELF_ST_BIND(sym.st_info) == STB_LOCAL) continue;
			name = elf_strptr(elf, sh.sh_link, sym.st_name);
			if (name && *name) emit_import(btf, kernel, unit, name, table, wrappers);
		}
	}
	elf_end(elf);
	close(fd);
	return 0;
}

static int scan_symbols(const struct btf *btf, Elf *kernel, const char *unit,
			const char *path, FILE *table, FILE *wrappers)
{
	char name[256];
	FILE *input = fopen(path, "r");
	if (!input) { perror(path); return -1; }
	while (fgets(name, sizeof(name), input)) {
		name[strcspn(name, "\r\n")] = 0;
		if (*name) emit_import(btf, kernel, unit, name, table, wrappers);
	}
	fclose(input);
	return 0;
}

int main(int argc, char **argv)
{
	struct btf *btf;
	Elf *kernel;
	FILE *table, *wrappers;
	int fd, rc = 0;
	if (argc < 6 || (argc - 4) % 2) {
		fprintf(stderr, "usage: %s vmlinux table.tsv candidates.c UNIT OBJECT ...\n", argv[0]);
		return 2;
	}
	elf_version(EV_CURRENT);
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf)) { fprintf(stderr, "cannot load BTF\n"); return 1; }
	fd = open(argv[1], O_RDONLY);
	if (fd < 0) { perror(argv[1]); btf__free(btf); return 1; }
	kernel = elf_begin(fd, ELF_C_READ, NULL);
	table = fopen(argv[2], "w");
	wrappers = fopen(argv[3], "w");
	if (!kernel || !table || !wrappers) { perror("output or vmlinux"); return 1; }
	fprintf(table, "unit\timport\tstatus\tbtf_id\n");
	fprintf(wrappers, "/* BTF-rendered candidates. Do not compile until effect contracts are supplied. */\n");
	for (int i = 4; i < argc; i += 2) {
		const char *path = argv[i + 1];
		size_t len = strlen(path);
		if (len >= 8 && !strcmp(path + len - 8, ".imports")) {
			if (scan_symbols(btf, kernel, argv[i], path, table, wrappers)) rc = 1;
		} else if (scan_object(btf, kernel, argv[i], path, table, wrappers)) rc = 1;
	}
	fclose(table);
	fclose(wrappers);
	elf_end(kernel);
	close(fd);
	btf__free(btf);
	return rc;
}
