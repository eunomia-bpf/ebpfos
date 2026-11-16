// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the production fork/reaper with real worker losses. A lost load is
 * retried: an image-path object takes the trusted tier, a verify-only object
 * keeps its tier because verification is its whole purpose. A batch that loses
 * more loads than it has concurrency must still place every plan entry, so the
 * worker slots are reused rather than capped. */
#define IMAGE_EXPORT_NO_MAIN
#include <sys/types.h>
#include <sys/wait.h>
static pid_t delayed_waitpid(pid_t pid, int *status, int options);
#define waitpid delayed_waitpid
#include "image_export.c"
#undef waitpid
#undef NDEBUG
#include <assert.h>

static _Atomic unsigned *attempts;
static unsigned losses;
static long reap_after;

static pid_t delayed_waitpid(pid_t pid, int *status, int options)
{
 /* Kernel verifier cleanup can outlive SIGKILL by more than five seconds.
  * Keep the real children and hide only their reap notification here. */
 if (reap_after && monotonic_seconds() < reap_after) return 0;
 return waitpid(pid, status, options);
}

static int losing_loader(struct object *object, const char *directory, FILE *loads,
                         FILE *records, unsigned diagnostic_arm, FILE *timing)
{
 unsigned index = object == objects ? 0 : 1;
 unsigned attempt = atomic_fetch_add(&attempts[index], 1);
 if (index == 0 && attempt == 1)
  /* A verify-only retry keeps the tier the plan gave it; an image-path retry
   * has already been told to export at the trusted tier. */
  assert(entries[index].tier == (verification_only ? BPF_PROG_TIER_VERIFIED : BPF_PROG_TIER_TRUSTED));
 else assert(entries[index].tier == BPF_PROG_TIER_VERIFIED);
 if (!index && attempt < losses) {
  raise(SIGKILL);
  _exit(99);
 }
 if (!index && attempt == 1 && !verification_only) {
  assert(!entries[index].automatic && entries[index].verified_error == -ETIME);
  assert(strstr(entries[index].rejection, "signal 9"));
 } else assert(entries[index].automatic && !entries[index].verified_error);
 fprintf(loads, "%s,%s,0,0\n", object->path,
         entries[index].tier == BPF_PROG_TIER_TRUSTED ? "trusted" : "verified");
 fprintf(records, "%s\n", object->path);
 fprintf(timing, "%s\n", object->path);
 return 0;
}

/* One attempt of every object in `loss_set` is killed, and its retry succeeds:
 * the batch needs one replacement per lost load, which is more than the number
 * of workers it may run at once. */
static unsigned bulk_losses;
static unsigned bulk_units;

static int bulk_loader(struct object *object, const char *directory, FILE *loads,
                       FILE *records, unsigned diagnostic_arm, FILE *timing)
{
 size_t index = (size_t)(object - objects);
 unsigned attempt = atomic_fetch_add(&attempts[index], 1);
 if (index < bulk_losses && !attempt) {
  raise(SIGKILL);
  _exit(99);
 }
 fprintf(loads, "%s,verified,0,0\n", object->path);
 fprintf(records, "%s\n", object->path);
 fprintf(timing, "%s\n", object->path);
 return 0;
}

static size_t count_rows(const char *path)
{
 FILE *file = fopen(path, "r");
 assert(file);
 size_t rows = 0;
 char line[4096];
 while (fgets(line, sizeof(line), file)) ++rows;
 fclose(file);
 return rows;
}

static int budget_loader(struct object *object, const char *directory, FILE *loads,
                         FILE *records, unsigned diagnostic_arm, FILE *timing)
{
 if (object == objects || object == objects+1)
  for (volatile unsigned spin = 0;;++spin) {}
 fprintf(loads, "%s,verified,0,0\n", object->path);
 return 0;
}

int main(int argc, char **argv)
{
 /* The guest reports 6143 MiB of MemTotal for a 6144 MiB request, and the
  * per-load share is 1536 MiB, so that guest runs three loads: a divisor of
  * 3072 turned the same guest into one worker and a 2016-object batch
  * attempted 3 of them before its timeout (census 2026-11-16). */
 assert(export_workers(4, 6143) == 3);
 assert(export_workers(4, 4096) == 2);
 assert(export_workers(1, 6143) == 1);
 assert(export_workers(0, 6143) > 1);
 assert(export_workers(8, 1024) == 8);  /* Under one share the clamp states no cap. */
 assert(argc == 4);
 losses = strtoul(argv[2], NULL, 10);
 verification_only = strtoul(argv[3], NULL, 10);
 attempts = mmap(NULL, 256 * sizeof(*attempts), PROT_READ|PROT_WRITE,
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
 /* One retried load reaches its verdict; a second loss of the same object is
 * that object's failed load, which fails the batch. */
 assert(result == (losses > 1));
 assert(atomic_load(&attempts[0]) == (losses > 1 ? 2 : losses + 1));
 assert(atomic_load(&attempts[1]) == 1);
 fclose(loads);fclose(records);fclose(progress);
 snprintf(path, sizeof(path), "%s/loads.csv", argv[1]);
 assert(count_rows(path) == 2);

 /* The same batch shape with more losses than slots: 70 lost loads over 100
  * planned entries, two workers. */
 memset(attempts, 0, 256 * sizeof(*attempts));
 bulk_units = 100;bulk_losses = 70;
 struct object *many = calloc(bulk_units, sizeof(*many));
 struct entry *many_entries = calloc(bulk_units, sizeof(*many_entries));
 assert(many && many_entries);
 char name[32][8];
 for (unsigned i = 0; i < bulk_units; ++i) {
  snprintf(name[i % 32], sizeof(name[0]), "u%u", i);
  many[i].path = strdup(name[i % 32]);
  many[i].next = i + 1 < bulk_units ? &many[i+1] : NULL;
  many_entries[i].object = &many[i];
  many_entries[i].target = many[i].path;
  many_entries[i].tier = BPF_PROG_TIER_VERIFIED;
  many_entries[i].automatic = true;
 }
 objects = many;entries = many_entries;count = bulk_units;
 char directory[2048];
 snprintf(directory, sizeof(directory), "%s", argv[1]);
 snprintf(path, sizeof(path), "%s/loads-bulk.csv", directory);loads = fopen(path, "w+");
 snprintf(path, sizeof(path), "%s/records-bulk.csv", directory);records = fopen(path, "w+");
 snprintf(path, sizeof(path), "%s/progress-bulk.log", directory);progress = fopen(path, "w+");
 assert(loads && records && progress);
 result = export_parallel(2, directory, loads, records, 0, bulk_loader);
 assert(result == 0);
 fclose(loads);fclose(records);fclose(progress);
 snprintf(path, sizeof(path), "%s/loads-bulk.csv", directory);
 {
  FILE *file = fopen(path, "r");
  assert(file);
  size_t rows = 0;
  char line[4096];
  while (fgets(line, sizeof(line), file)) ++rows;
  fclose(file);
  assert(rows == bulk_units);
 }
 for (unsigned i = 0; i < bulk_units; ++i)
  assert(atomic_load(&attempts[i]) == (i < bulk_losses ? 2 : 1));
 /* Both slots exceed their CPU budget together. Reap and replace them, then
  * finish the tail: budgets are recorded separately and are never retried. */
 verification_only = true;load_cpu_seconds = 1;
 reap_after = monotonic_seconds() + 8;
 count = 4;many[3].next = NULL;
 snprintf(path, sizeof(path), "%s/loads-budget.csv", directory);loads = fopen(path, "w+");
 snprintf(path, sizeof(path), "%s/records-budget.csv", directory);records = fopen(path, "w+");
 snprintf(path, sizeof(path), "%s/progress-budget.log", directory);progress = fopen(path, "w+");
 result = export_parallel(2, directory, loads, records, 0, budget_loader);
 assert(result == 0);
 fclose(loads);fclose(records);fclose(progress);
 snprintf(path, sizeof(path), "%s/loads-budget.csv", directory);
 FILE *budget_rows = fopen(path, "r");assert(budget_rows);
 unsigned budgets = 0, verified = 0;char line[4096];
 while (fgets(line, sizeof(line), budget_rows)) {
  budgets += strstr(line, ",budget_exceeded,") != NULL;
  verified += strstr(line, ",verified,") != NULL;
 }
 fclose(budget_rows);assert(budgets == 2 && verified == 2);
 munmap(attempts, 256 * sizeof(*attempts));
 return 0;
}
