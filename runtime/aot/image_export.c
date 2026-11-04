// SPDX-License-Identifier: GPL-2.0-only
/* Use the production component loader and its real source/stack/tier contracts.
 * No links are created: this process only admits and exports build artifacts.
 */
#define main image_link_main
#include "../link/image_link.c"
#undef main
#include <sys/stat.h>
#include "export.h"

/* CSV quoting preserves multiline verifier text without parsing it in C. */
static void csv_text(FILE *file, const char *text)
{
 fputc('"', file);
 for (const char *p = text ?: ""; *p; ++p) {
  if (*p == '"') fputc('"', file);
  fputc(*p, file);
 }
 fputc('"', file);
}

int main(int argc, char **argv)
{
	char path[2048];
	struct rlimit original;
	struct btf *types = NULL;
	FILE *records, *loads;
	int rc, result = 0;
 unsigned diagnostic_arm = 0;
 FILE *diagnostic = fopen("/sys/module/kernel/parameters/ebpfos_verifier_ablation", "re");
 if (diagnostic) { if (fscanf(diagnostic, "%u", &diagnostic_arm) != 1) return 2; fclose(diagnostic); }
 /* Keep diagnostic artifacts quarantined even without the parameter sysfs view. */
 FILE *command_line = fopen("/proc/cmdline", "re");
 if (command_line) {
  char *line = NULL; size_t length = 0;
  if (getline(&line, &length, command_line) >= 0) {
   char *arm = strstr(line, "ebpfos_verifier_ablation=");
   if (arm && sscanf(arm, "ebpfos_verifier_ablation=%u", &diagnostic_arm) != 1) return 2;
  }
  free(line); fclose(command_line);
 }

	if (argc != 3) {
		fprintf(stderr, "usage: %s plan.tsv output-directory\n", argv[0]);
		return 2;
	}
	mkdir(argv[2], 0755);
	snprintf(path, sizeof(path), "%s/objects.csv", argv[2]);
	records = fopen(path, "w");
	if (!records) return 2;
	fprintf(records, "program,index,function,tier,error,file,bytes,jit_error\n");
	snprintf(path, sizeof(path), "%s/loads.csv", argv[2]);
	loads = fopen(path, "w");
	if (!loads) return 2;
	fprintf(loads, "function,tier,load_error,verified_error,program,verifier_log_level,rejection%s\n",
         diagnostic_arm ? ",verification" : "");
	/* Shared table-entry resolution needs the same native BTF as live loading. */
	source_fd = source_btf(NULL, &types);
	if (source_fd < 0) {
		fprintf(stderr, "source BTF: %d\n", source_fd);
		return 1;
	}
	source_types = types;
	rc = read_plan(argv[1]);
	if (rc) return 2;
	reserve_file_descriptors(&original);
	/* Export does not attach programs. Native component entry contexts still
	 * use their source BTF arguments; changing them to syscall contexts would
	 * replace typed native pointers with unrelated syscall-buffer arguments. */
	for (struct object *object = objects; object; object = object->next) {
		rc = load_object(object);
		for (size_t i = 0; i < count; i++) {
			if (entries[i].object != object) continue;
			fprintf(loads, "%s,%s,%d,%d,entry-%zu,%u,", entries[i].target,
				rc ? object->native_error ? "native" : "pipeline_bug" : entries[i].tier == BPF_PROG_TIER_VERIFIED ? diagnostic_arm ? "diagnostic_pass" : "verified" : "trusted",
				rc, entries[i].verified_error, i, entries[i].rejection_log_level);
   csv_text(loads, entries[i].rejection);
   if (diagnostic_arm) { fputc(',', loads); csv_text(loads, entries[i].verification); }
   fputc('\n', loads);
		}
		fflush(loads);
		if (rc) {
			fprintf(stderr, "%s: load %s: %d\n", object->native_error ? "JIT failure" : "pipeline bug", object->path, rc);
			if (!object->native_error) result = 1;
		}
		for (size_t i = 0; i < count; i++) {
			if (entries[i].object != object) continue;
			char label[64];
			snprintf(label, sizeof(label), "entry-%zu", i);
			if (!rc && !diagnostic_arm && aot_export_fd(entries[i].fd, label, argv[2], records)) result = 1;
			free(entries[i].rejection); entries[i].rejection = NULL;
			free(entries[i].verification); entries[i].verification = NULL;
			free(entries[i].sizes); entries[i].sizes = NULL;
		}
		/* Export owns no live version. Release each object's kernel programs,
		 * maps and userspace BTF before admitting the next census function. */
		bpf_object__close(object->bpf); object->bpf = NULL;
		free(object->data); object->data = NULL;
	}
	fclose(loads);
	btf__free(types);
	fclose(records);
	return result;
}
