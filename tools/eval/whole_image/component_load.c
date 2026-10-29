// SPDX-License-Identifier: GPL-2.0-only
/* Measure a component through the production image loader, without publishing
 * or executing it. The same object is tried separately in each requested tier.
 */
#include <bpf/libbpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static char *census_log;
static size_t census_log_size;

static struct bpf_object *census_open(const char *path,
                                    const struct bpf_object_open_opts *original)
{
 struct bpf_object_open_opts opts = {.sz = sizeof(opts)};
 if (original) opts = *original;
 opts.kernel_log_buf = census_log;
 opts.kernel_log_size = census_log_size;
 opts.kernel_log_level = 2;
 return bpf_object__open_file(path, &opts);
}

#define bpf_object__open_file census_open
#define main image_publication_main
#include "../../../runtime/link/image_link.c"
#undef main
#undef bpf_object__open_file

static void census_json_string(FILE *file, const char *value)
{
 fputc('"', file);
 for (const unsigned char *p = (const unsigned char *)value; *p; ++p) {
  if (*p == '"' || *p == '\\') fputc('\\', file);
  if (*p < 32) fprintf(file, "\\u%04x", *p);
  else fputc(*p, file);
 }
 fputc('"', file);
}

static int census_resident_functions(FILE *file)
{
 bool comma = false;
 for (size_t i = 0; i < count; ++i) {
  struct bpf_prog_info info = {};uint32_t size = sizeof(info);
  if (bpf_prog_get_info_by_fd(entries[i].fd, &info, &size)) return -errno;
  uint32_t nfunctions = info.nr_func_info;
  struct bpf_func_info *functions = calloc(nfunctions, sizeof(*functions));
  if (!functions) return -ENOMEM;
  memset(&info, 0, sizeof(info));size = sizeof(info);
  info.nr_func_info = nfunctions;info.func_info = (uintptr_t)functions;
  info.func_info_rec_size = sizeof(*functions);
  int rc = bpf_prog_get_info_by_fd(entries[i].fd, &info, &size);
  if (rc) {free(functions);return -errno;}
  for (uint32_t j = 0; j < nfunctions; ++j) {
   const struct btf_type *type = btf__type_by_id(bpf_object__btf(objects->bpf), functions[j].type_id);
   if (!type || !btf_is_func(type)) {free(functions);return -EINVAL;}
   const char *name = btf__name_by_offset(bpf_object__btf(objects->bpf), type->name_off);
   if (comma) fputc(',', file);
   census_json_string(file, name);comma = true;
  }
  free(functions);
 }
 return 0;
}

int main(int argc, char **argv)
{
 if (argc != 4 || (strcmp(argv[3], "verified") && strcmp(argv[3], "trusted"))) {
  fprintf(stderr, "component-load PLAN PREFIX verified|trusted\n");return 2;
 }
 census_log_size = 32U * 1024U * 1024U;
 census_log = calloc(1, census_log_size);
 if (!census_log) return 2;
 int rc = read_plan(argv[1]);
 if (rc) return 2;
 /* Each invocation owns exactly one component object. read_plan and
  * load_object retain the production target, stack and tier contracts.
  */
 if (!objects || objects->next) return 2;
 unsigned tier = !strcmp(argv[3], "trusted") ? BPF_PROG_TIER_TRUSTED : BPF_PROG_TIER_VERIFIED;
 for (size_t i = 0; i < count; ++i) entries[i].tier = tier;
 struct rlimit original;
 reserve_file_descriptors(&original);
 struct btf *types = NULL;
 source_fd = source_btf(NULL, &types);
 const char *stage = "source_btf";
 if (source_fd < 0) rc = source_fd;
 else {
  char *folder = strdup(argv[1]), *slash = strrchr(folder, '/');
  if (slash) {*slash = 0;if (chdir(*folder ? folder : "/")) rc = -errno;}
  free(folder);
  stage = "load";
  if (!rc) rc = load_object(objects);
 }
 size_t used = strnlen(census_log, census_log_size);
 char path[PATH_MAX];
 snprintf(path, sizeof(path), "%s.verifier", argv[2]);
 FILE *log = fopen(path, "w");
 if (!log) return 3;
 fwrite(census_log, 1, used, log);fclose(log);
 snprintf(path, sizeof(path), "%s.json", argv[2]);
 FILE *result = fopen(path, "w");
 if (!result) return 3;
 fprintf(result, "{\"rc\":%d,\"stage\":\"%s\",\"tier\":\"%s\",\"programs\":%zu,"
         "\"verifier_log_bytes\":%zu,\"verifier_log_full\":%s}\n",
         rc, stage, argv[3], count, used, used >= census_log_size-1 ? "true" : "false");
 /* Record actual resident bodies, including private copies, rather than
  * inferring that every definition in .text reached BPF_PROG_LOAD.
  */
 fclose(result);
 snprintf(path, sizeof(path), "%s.functions.json", argv[2]);
 result = fopen(path, "w");
 if (!result) return 3;
 fputc('[', result);
 int info_rc = rc ? 0 : census_resident_functions(result);
 fputs("]\n", result);fclose(result);
 if (info_rc) return 3;
 /* Process exit closes all program/map fds. No entry link was created. */
 return 0;
}
