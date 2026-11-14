// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the production fork/reaper with real worker losses. */
#define IMAGE_EXPORT_NO_MAIN
#include "image_export.c"
#undef NDEBUG
#include <assert.h>

static _Atomic unsigned *attempts;
static unsigned losses;

static int losing_loader(struct object *object, const char *directory, FILE *loads,
                         FILE *records, unsigned diagnostic_arm, FILE *timing)
{
 unsigned index = object == objects ? 0 : 1;
 unsigned attempt = atomic_fetch_add(&attempts[index], 1);
 assert(entries[index].tier == (index == 0 && attempt == 1 ?
                               BPF_PROG_TIER_TRUSTED : BPF_PROG_TIER_VERIFIED));
 if (!index && attempt < losses) {
  raise(SIGKILL);
  _exit(99);
 }
 if (!index && attempt == 1) {
  assert(!entries[index].automatic && entries[index].verified_error == -ETIME);
  assert(strstr(entries[index].rejection, "signal 9"));
 } else assert(entries[index].automatic && !entries[index].verified_error);
 fprintf(loads, "%s,%s,0,0\n", object->path,
         entries[index].tier == BPF_PROG_TIER_TRUSTED ? "trusted" : "verified");
 fprintf(records, "%s\n", object->path);
 fprintf(timing, "%s\n", object->path);
 return 0;
}

int main(int argc, char **argv)
{
 assert(argc == 4);
 losses = strtoul(argv[2], NULL, 10);
 verification_only = strtoul(argv[3], NULL, 10);
 attempts = mmap(NULL, 2 * sizeof(*attempts), PROT_READ|PROT_WRITE,
                 MAP_SHARED|MAP_ANONYMOUS, -1, 0);
 assert(attempts != MAP_FAILED);
 struct object units[2] = {{.path = "lost", .next = &units[1]}, {.path = "stable"}};
 struct entry planned[2] = {
  {.object = &units[0], .target = "lost", .tier = BPF_PROG_TIER_VERIFIED, .automatic = true},
  {.object = &units[1], .target = "stable", .tier = BPF_PROG_TIER_VERIFIED, .automatic = true}
 };
 objects = units;entries = planned;count = 2;
 char path[2048];
 snprintf(path, sizeof(path), "%s/loads.csv", argv[1]);FILE *loads = fopen(path, "w+");
 snprintf(path, sizeof(path), "%s/records.csv", argv[1]);FILE *records = fopen(path, "w+");
 snprintf(path, sizeof(path), "%s/progress.log", argv[1]);progress = fopen(path, "w+");
 assert(loads && records && progress);
 int result = export_parallel(2, argv[1], loads, records, 0, losing_loader);
 assert(result == (losses > (verification_only ? 0 : 1)));
 assert(atomic_load(&attempts[0]) == (verification_only && losses ? 1 : losses > 1 ? 2 : losses + 1));
 assert(atomic_load(&attempts[1]) == 1);
 fclose(loads);fclose(records);fclose(progress);
 munmap(attempts, 2 * sizeof(*attempts));
 return 0;
}
