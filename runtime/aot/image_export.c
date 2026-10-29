// SPDX-License-Identifier: GPL-2.0-only
/* Use the production component loader and its real source/stack/tier contracts.
 * No links are created: this process only admits and exports build artifacts.
 */
#define main image_link_main
#include "../link/image_link.c"
#undef main
#include <sys/stat.h>
#include "export.h"

/* A source body need not have a resident replacement target. Try a detached
 * build context after a live-target refusal, then use the existing
 * privileged trusted tier if source/native debug prototypes differ. Neither
 * the admission caller nor these build-only programs is executed here.
 */
static int load_export_object(struct object *object)
{
	int rc = load_object(object);

	if (!rc || (rc != -EINVAL && rc != -ENOENT && rc != -ESRCH &&
	            rc != -EOPNOTSUPP && rc != -EACCES && rc != -E2BIG))
		return rc;
	for (size_t i = 0; i < count; i++)
		if (entries[i].object == object && !entries[i].automatic)
			return rc;
	fprintf(stderr, "detached AOT preflight retry\t%s\t%d\n", object->path, rc);
	bpf_object__close(object->bpf);object->bpf = NULL;
	object->load_type = BPF_PROG_TYPE_SYSCALL;
	for (size_t i = 0; i < count; i++)
		if (entries[i].object == object) {
			entries[i].tier = BPF_PROG_TIER_VERIFIED;
			entries[i].verified_error = 0;
			free(entries[i].rejection);entries[i].rejection = NULL;
			free(entries[i].verification);entries[i].verification = NULL;
		}
	rc = load_object(object);
	if (!rc || object->loading ||
	    (rc != -EINVAL && rc != -ENOENT && rc != -ESRCH && rc != -EOPNOTSUPP))
		return rc;
	fprintf(stderr, "trusted AOT preflight retry\t%s\t%d\n", object->path, rc);
	for (size_t i = 0; i < count; i++)
		if (entries[i].object == object) {
			entries[i].verified_error = rc;
			entries[i].tier = BPF_PROG_TIER_TRUSTED;
		}
	bpf_object__close(object->bpf);object->bpf = NULL;
	return load_object(object);
}

int main(int argc, char **argv)
{
	char path[2048];
	struct rlimit original;
	FILE *records, *loads;
	int rc, result = 0;

	if (argc != 3) {
		fprintf(stderr, "usage: %s plan.tsv output-directory\n", argv[0]);
		return 2;
	}
	mkdir(argv[2], 0755);
	snprintf(path, sizeof(path), "%s/objects.csv", argv[2]);
	records = fopen(path, "w");
	if (!records) return 2;
	fprintf(records, "program,index,function,tier,error,file,bytes\n");
	snprintf(path, sizeof(path), "%s/loads.csv", argv[2]);
	loads = fopen(path, "w");
	if (!loads) return 2;
	fprintf(loads, "function,tier,load_error,verified_error\n");
	rc = read_plan(argv[1]);
	if (rc) return 2;
	reserve_file_descriptors(&original);
	/* Build artifacts have no live replacement target. Native BTF imports
	 * still resolve through libbpf, and load_object keeps verifier-first tiers. */
	for (struct object *object = objects; object; object = object->next)
		object->load_type = BPF_PROG_TYPE_SYSCALL;
	for (struct object *object = objects; object; object = object->next) {
		rc = load_export_object(object);
		for (size_t i = 0; i < count; i++) {
			if (entries[i].object != object) continue;
			fprintf(loads, "%s,%s,%d,%d\n", entries[i].target,
				rc ? "native" : entries[i].tier == BPF_PROG_TIER_VERIFIED ? "verified" : "trusted",
				rc, entries[i].verified_error);
		}
		fflush(loads);
		if (rc) { fprintf(stderr, "load %s: %d\n", object->path, rc); result = 1; }
		for (size_t i = 0; i < count; i++) {
			if (entries[i].object != object) continue;
			char label[64];
			snprintf(label, sizeof(label), "entry-%zu", i);
			if (!rc && aot_export_fd(entries[i].fd, label, argv[2], records)) result = 1;
			free(entries[i].rejection); entries[i].rejection = NULL;
			free(entries[i].verification); entries[i].verification = NULL;
			free(entries[i].sizes); entries[i].sizes = NULL;
		}
		/* Export owns no live version. Release each object's kernel programs,
		 * maps and userspace BTF before admitting the next census function. */
		bpf_object__close(object->bpf); object->bpf = NULL;
	}
	fclose(loads);
	fclose(records);
	return result;
}
