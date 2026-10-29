// SPDX-License-Identifier: GPL-2.0-only
/* Use the production component loader and its real source/stack/tier contracts.
 * No links are created: this process only admits and exports build artifacts.
 */
#define main image_link_main
#include "../link/image_link.c"
#undef main
#include <sys/stat.h>
#include "export.h"

int main(int argc, char **argv)
{
	char path[2048];
	struct rlimit original;
	struct btf *types = NULL;
	FILE *records;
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
	rc = read_plan(argv[1]);
	if (rc) return 2;
	reserve_file_descriptors(&original);
	source_fd = source_btf(NULL, &types);
	if (source_fd < 0) return 2;
	for (struct object *object = objects; object; object = object->next) {
		rc = load_object(object);
		if (rc) { fprintf(stderr, "load %s: %d\n", object->path, rc); result = 1; continue; }
		for (size_t i = 0; i < count; i++) {
			if (entries[i].object != object) continue;
			char label[64];
			snprintf(label, sizeof(label), "entry-%zu", i);
			rc = aot_export_fd(entries[i].fd, label, argv[2], records);
			if (rc) result = 1;
		}
	}
	fclose(records);
	return result;
}
