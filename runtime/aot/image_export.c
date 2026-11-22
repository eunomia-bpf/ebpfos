// SPDX-License-Identifier: GPL-2.0-only
/* Use the production component loader and its real source/stack/tier contracts.
 * No links are created: this process only admits and exports build artifacts.
 */
#define main image_link_main
#include "../link/image_link.c"
#undef main
#include <sys/stat.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <stdatomic.h>
#include <time.h>
#include "export.h"

static FILE *progress;
/* A flag comparison loads the same compiled definition twice and needs the
 * emitted machine code from both, which no export otherwise keeps. */
static bool dump_jited, dump_jited_pair;
/* Offline verify-only scheduling budget; it never changes a program or the
 * kernel verifier's limits. Waiting for the verifier lock costs no CPU.
 * A retained verified load took22.02 wall seconds in the2026-11-15 census
 * (VERIFIED's per-load timing-file join). This is not an isolated CPU sample.
 * Keep the full-census60CPU-second budget conservatively; the64-entry short
 * control does not cover that verified tail. Stopped loads get no verdict.
 */
static unsigned load_cpu_seconds = 60;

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


static int export_object(struct object *object, const char *directory,
                         FILE *loads, FILE *records, unsigned diagnostic_arm, FILE *timing)
{
 int rc, result = 0;
	if (progress) fprintf(progress, "AOT load begin %s\n", object->path);
	struct timespec started, finished;
	if (timing) clock_gettime(CLOCK_MONOTONIC, &started);
	rc = load_object(object);
	if (timing) {
		clock_gettime(CLOCK_MONOTONIC, &finished);
		csv_text(timing, object->path);
		fprintf(timing, ",%ld,%llu,%llu\n", (long)getpid(),
			(unsigned long long)started.tv_sec*1000000000+started.tv_nsec,
			(unsigned long long)finished.tv_sec*1000000000+finished.tv_nsec);
	}
	for (size_t i = 0; i < count; i++) {
		if (entries[i].object != object) continue;
		struct entry *attempt = &entries[entries[i].load_index];
		fprintf(loads, "%s,%s,%d,%d,entry-%zu,%u,", entries[i].target,
			verification_only ? (rc ? attempt->verified_error ? "rejected" : "load_infrastructure" : private_prototypes ? "prototype_pass" : diagnostic_arm ? "diagnostic_pass" : "verified") : rc ? object->native_error ? "native" : !attempt->automatic && attempt->verified_error ? "verified_load_failed" : "pipeline_bug" : "trusted_load_ok",
			rc, attempt->verified_error, i, attempt->rejection_log_level);
   csv_text(loads, attempt->rejection ?: (verification_only ? attempt->verification : NULL));
   if (diagnostic_arm) { fputc(',', loads); csv_text(loads, entries[i].verification); }
   fprintf(loads, ",%u,%u,%s,%u,%u\n", attempt->bodies, attempt->rejection_log_truncated,
           private_prototypes ? "private_prototypes" : "normal", object->prototype_functions,
           attempt->prototype_entry_changed);
	}
	fflush(loads);
	if (rc) {
		fprintf(stderr, "%s: load %s: %d\n", object->native_error ? "JIT failure" : object->loading && !object->loading->automatic && object->loading->verified_error ? "verified load failed" : "pipeline bug", object->path, rc);
		if (!object->native_error && !(verification_only && object->loading && object->loading->verified_error)) result = 1;
	}
	for (size_t i = 0; i < count; i++) {
		if (entries[i].object != object) continue;
		char label[64];
		snprintf(label, sizeof(label), "entry-%zu", i);
		if (!rc && dump_jited && (aot_dump_jited(entries[i].fd, label, directory) || aot_dump_xlated(entries[i].fd, label, directory))) result = 1;
		if (!rc && !diagnostic_arm && !verification_only && aot_export_fd(entries[i].fd, label, directory, records)) result = 1;
	}
	/* The second half of a byte comparison: the same compiled definition and
	 * the same plan, loaded again with the one flag the image sets on every
	 * definition and the census does not. Every other load option stays as the
	 * first pass had it, so a byte difference between the two JIT images is
	 * that flag's own. A JIT image also carries absolute call and data
	 * addresses, which move with the load; the xlated instruction stream does
	 * not, so the second pair names what the verifier emitted. */
	if (!rc && dump_jited_pair) {
		verify_trusted = true;
		bpf_object__close(object->bpf);object->bpf = NULL;
		object->data_size = 0;
		rc = load_object(object);
		if (!rc) for (size_t i = 0; i < count; i++) if (entries[i].object == object) {
			char label[64];
			snprintf(label, sizeof(label), "entry-%zu-trusted", i);
			if (aot_dump_jited(entries[i].fd, label, directory) || aot_dump_xlated(entries[i].fd, label, directory)) result = 1;
		}
		verify_trusted = false;
		fprintf(stderr, "paired trusted load\t%s\t%d\n", object->path, rc);
		if (rc) result = 1;
	}
	/* A third load, this time with the flag left as the first pass had it, so
	 * the caller can subtract load-to-load address movement from the flag's
	 * own difference. Without it a JIT image difference cannot be attributed. */
	if (!rc && dump_jited_pair) {
		bpf_object__close(object->bpf);object->bpf = NULL;
		object->data_size = 0;
		rc = load_object(object);
		if (!rc) for (size_t i = 0; i < count; i++) if (entries[i].object == object) {
			char label[64];
			snprintf(label, sizeof(label), "entry-%zu-repeat", i);
			if (aot_dump_jited(entries[i].fd, label, directory) || aot_dump_xlated(entries[i].fd, label, directory)) result = 1;
		}
		fprintf(stderr, "repeated verified load\t%s\t%d\n", object->path, rc);
		if (rc) result = 1;
	}
	for (size_t i = 0; i < count; i++) {
		if (entries[i].object != object) continue;
		free(entries[i].rejection); entries[i].rejection = NULL;
		free(entries[i].verification); entries[i].verification = NULL;
		free(entries[i].sizes); entries[i].sizes = NULL;
	}
	/* Export owns no live version. Release each object's kernel programs,
	 * maps and userspace BTF before admitting the next census function. */
	bpf_object__close(object->bpf); object->bpf = NULL;
	free(object->data); object->data = NULL;
	if (progress) fprintf(progress, "AOT load complete %s rc=%d\n", object->path, rc);
 return result;
}

static int join_part(FILE *output, const char *directory, const char *kind, size_t index)
{
 char path[2048], buffer[16384];
 snprintf(path, sizeof(path), "%s/.%s-%zu.csv", directory, kind, index);
 FILE *input = fopen(path, "r");
 if (!input) return 1;
 size_t length;
 while ((length = fread(buffer, 1, sizeof(buffer), input)))
  if (fwrite(buffer, 1, length, output) != length) {fclose(input);return 1;}
 int error = ferror(input);
 fclose(input);
 return error;
}

enum { EXPORT_MAX_WORKERS = 64, EXPORT_HUNG_SECONDS = 300 };

/* Shared between the parent and its forked load workers. Each worker
 * publishes the object it is loading and when it started, so the parent can
 * tell which object a stopped or silent worker was holding. */
struct export_work {
 _Atomic size_t next;
 _Atomic int result;
 _Atomic size_t current[EXPORT_MAX_WORKERS];
 _Atomic long since[EXPORT_MAX_WORKERS];
 _Atomic long cpu_since[EXPORT_MAX_WORKERS];
 /* A load a stalled or killed worker lost is retried once, and the retry
  * reaches a verdict: an image-path object switches to the trusted tier without
  * another verification, and a verify-only object is verified again, because a
  * killed verify-only load supplies no verdict at all. */
 _Atomic size_t retry_count, retry_next;
 size_t retry[EXPORT_MAX_WORKERS * 4];
 /* Part files written so far, so the join can report a batch that lost rows. */
 _Atomic size_t done;
};

static long monotonic_seconds(void)
{
 struct timespec now;
 clock_gettime(CLOCK_MONOTONIC, &now);
 return now.tv_sec;
}

/* CPU time a load worker has used, including the verifier inside bpf().
 * The user and system ticks of /proc/PID/stat need no POSIX CPU-time
 * clock: a guest kernel without CONFIG_POSIX_TIMERS has none, and a fixed
 * -1 reading made every load longer than EXPORT_HUNG_SECONDS look idle. */
static long worker_cpu_ms(pid_t pid)
{
 char path[64], text[1024];
 unsigned long user, system;
 long ticks = sysconf(_SC_CLK_TCK);
 snprintf(path, sizeof(path), "/proc/%d/stat", (int)pid);
 FILE *file = fopen(path, "re");
 if (!file) return -1;
 size_t length = fread(text, 1, sizeof(text)-1, file);
 fclose(file);
 text[length] = 0;
 char *name_end = strrchr(text, ')');
 if (!name_end || ticks <= 0 ||
     sscanf(name_end+1, " %*c %*d %*d %*d %*d %*d %*u %*u %*u %*u %*u %lu %lu", &user, &system) != 2)
  return -1;
 return (long)((user+system)*1000/(unsigned long)ticks);
}

/* Whether the worker is waiting for a core rather than for an event. State
 * 'R' in /proc/PID/stat is runnable: on a host that runs more guests than
 * cores, a worker sits in R for long stretches with its tick count frozen,
 * which is starvation and not a hang. */
static bool worker_runnable(pid_t pid)
{
 char path[64], text[1024], state = 0;
 snprintf(path, sizeof(path), "/proc/%d/stat", (int)pid);
 FILE *file = fopen(path, "re");
 if (!file) return false;
 size_t length = fread(text, 1, sizeof(text)-1, file);
 fclose(file);
 text[length] = 0;
 char *name_end = strrchr(text, ')');
 if (!name_end || sscanf(name_end+1, " %c", &state) != 1) return false;
 return state == 'R';
}

static FILE *part_file(const char *directory, const char *kind, size_t index)
{
 char path[2048];
 snprintf(path, sizeof(path), "%s/.%s-%zu.csv", directory, kind, index);
 return fopen(path, "w");
}

typedef int (*export_loader)(struct object *, const char *, FILE *, FILE *, unsigned, FILE *);

static void export_worker(struct export_work *work, unsigned slot, struct object **units,
                          size_t length, const char *directory, unsigned diagnostic_arm,
                          export_loader load)
{
 size_t index;
 for (;;) {
  /* A worker takes a lost load first: that object has no verdict yet. */
  int taken = 0;
  size_t r = atomic_load(&work->retry_next);
  while (r < atomic_load(&work->retry_count))
   if (atomic_compare_exchange_weak(&work->retry_next, &r, r + 1)) {
    index = work->retry[r];taken = 1;break;
   }
  if (!taken && (index = atomic_fetch_add(&work->next, 1)) >= length) break;
  FILE *part_loads = part_file(directory, "loads", index);
  FILE *part_records = part_file(directory, "objects", index);
  FILE *timing = part_file(directory, "timing", index);
  if (!part_loads || !part_records || !timing) {atomic_store(&work->result, 1);break;}
  atomic_store(&work->since[slot], monotonic_seconds());
  atomic_store(&work->cpu_since[slot], worker_cpu_ms(getpid()));
  atomic_store(&work->current[slot], index);
  if (load(units[index], directory, part_loads, part_records, diagnostic_arm, timing))
   atomic_store(&work->result, 1);
  atomic_store(&work->current[slot], SIZE_MAX);
  atomic_fetch_add(&work->done, 1);
  if (fclose(part_loads) | fclose(part_records) | fclose(timing))
   atomic_store(&work->result, 1);
 }
 fflush(NULL);
 _exit(0);
}

/* A load that never returned, or whose worker died, is that object's failed
 * load, recorded like any other; the batch continues with the next object. */
static void record_stopped_load(struct export_work *work, struct object *object, size_t index,
                                const char *directory, unsigned diagnostic_arm, const char *reason,
                                bool budget)
{
 FILE *part_loads = part_file(directory, "loads", index);
 FILE *part_records = part_file(directory, "objects", index);
 FILE *timing = part_file(directory, "timing", index);
 if (part_loads) {
  for (size_t i = 0; i < count; i++) {
   if (entries[i].object != object) continue;
   fprintf(part_loads, "%s,%s,%d,0,entry-%zu,0,", entries[i].target,
           budget ? "budget_exceeded" : "pipeline_bug", -ETIME, i);
   csv_text(part_loads, reason);
   if (diagnostic_arm) { fputc(',', part_loads); csv_text(part_loads, ""); }
   fprintf(part_loads, ",0,0,normal,%u,0\n", object->prototype_functions);
  }
  if (fclose(part_loads)) atomic_store(&work->result, 1);
 }
 if (part_records) fclose(part_records);
 if (timing) fclose(timing);
 atomic_fetch_add(&work->done, 1);
 if (!budget) atomic_store(&work->result, 1);
 if (progress) fprintf(progress, "AOT load stopped %s: %s\n", object->path, reason);
}

/* Forked workers keep the production loader's mutable libbpf state private.
 * Their object exports have unique entry labels; join CSV parts in plan order. */
static int export_parallel(unsigned jobs, const char *directory, FILE *loads,
                           FILE *records, unsigned diagnostic_arm, export_loader load)
{
 size_t length = 0;
 for (struct object *object = objects; object; object = object->next) ++length;
 if (!length) return 0;
 if (jobs > length) jobs = length;
 struct object **units = calloc(length, sizeof(*units));
 if (jobs > EXPORT_MAX_WORKERS) jobs = EXPORT_MAX_WORKERS;
 pid_t *children = calloc(EXPORT_MAX_WORKERS, sizeof(*children));
 long stopped_at[EXPORT_MAX_WORKERS] = {0};
 char *retried = calloc(length, 1);
 long cpu_ms[EXPORT_MAX_WORKERS] = {0}, busy_at[EXPORT_MAX_WORKERS] = {0}, beat = 0;
 struct export_work *work = mmap(NULL, sizeof(*work), PROT_READ|PROT_WRITE,
                                 MAP_SHARED|MAP_ANONYMOUS, -1, 0);
 if (!units || !children || work == MAP_FAILED) return 1;
 atomic_init(&work->next, 0);atomic_init(&work->result, 0);
 atomic_init(&work->retry_count, 0);atomic_init(&work->retry_next, 0);
 atomic_init(&work->done, 0);
 for (unsigned slot = 0; slot < EXPORT_MAX_WORKERS; ++slot) {
  atomic_init(&work->current[slot], SIZE_MAX);atomic_init(&work->since[slot], 0);
  atomic_init(&work->cpu_since[slot], 0);
 }
 size_t index = 0;
 for (struct object *object = objects; object; object = object->next) units[index++] = object;
 fprintf(stderr, "export load workers: %u\n", jobs);
 fflush(NULL);
 unsigned workers = 0;
 for (; workers < jobs; ++workers) {
  pid_t child = fork();
  if (child < 0) {atomic_store(&work->result, 1);break;}
  if (!child) {
   fclose(loads);fclose(records);
   export_worker(work, workers, units, length, directory, diagnostic_arm, load);
  }
  children[workers] = child;
 }
/* Reap workers. A worker that used no CPU on one object for
 * EXPORT_HUNG_SECONDS, or one that died while loading, loses only that
 * object: it is queued for one retry, the worker is stopped, and a
 * replacement takes its own slot. Verify-only loads that exhaust their CPU
 * budget receive a separate non-verdict row and are not retried. CPU-active
 * loads otherwise run to their end. A stopped worker can still be releasing
 * verifier state in the kernel; its slot is reused after it is reaped. The
 * outer guest timeout bounds that wait. Active loads are reported every minute so the console
 * stays live. Slots are reused for the whole batch: a guest with many lost
 * loads needs more replacements than the batch has concurrency, and capping
 * the total left the plan's tail with no load and no row at all (census
 * 2026-11-15: 7,688 planned objects, no verdict).
 */
 for (;;) {
  int status;
  pid_t child = waitpid(-1, &status, WNOHANG);
  if (child < 0 && errno == EINTR) continue;
  int replace = 0;
  if (child > 0) {
   unsigned slot = 0;
   while (slot < jobs && children[slot] != child) ++slot;
   if (slot == jobs) continue;
   size_t held = atomic_exchange(&work->current[slot], SIZE_MAX);
   if (!stopped_at[slot] || held != SIZE_MAX) {
    if (held != SIZE_MAX) {
     char reason[96];
     snprintf(reason, sizeof(reason), "load worker ended during this load (%s %d)",
              WIFSIGNALED(status) ? "signal" : "exit",
              WIFSIGNALED(status) ? WTERMSIG(status) : WEXITSTATUS(status));
     /* A killed attempt supplies no verdict. An image-path object takes the
      * trusted tier without another verification; a verify-only object is
      * retried, because verification is the whole reason for its load. */
     size_t queued = atomic_load(&work->retry_count);
     if (WIFSIGNALED(status) && !retried[held] && queued < EXPORT_MAX_WORKERS * 4) {
      retried[held] = 1;
      if (!verification_only)
       for (size_t i = 0; i < count; ++i) if (entries[i].object == units[held]) {
        entries[i].tier = BPF_PROG_TIER_TRUSTED;entries[i].automatic = false;
        entries[i].verified_error = -ETIME;
        free(entries[i].rejection);entries[i].rejection = strdup(reason);
        entries[i].rejection_log_level = 4;
       }
      work->retry[queued] = held;atomic_store(&work->retry_count, queued + 1);
      if (progress) fprintf(progress, "AOT load retried after worker loss %s: %s\n",
                            units[held]->path, reason);
     } else
      record_stopped_load(work, units[held], held, directory, diagnostic_arm, reason, false);
     replace = 1;
    } else if (!WIFEXITED(status) || WEXITSTATUS(status)) atomic_store(&work->result, 1);
   }
   children[slot] = 0;
   replace = 1;
  }
  unsigned active = 0;
  long now = monotonic_seconds();
  int report = progress && now - beat >= 60;
  if (report) beat = now;
  for (unsigned slot = 0; slot < jobs; ++slot) {
   if (!children[slot] || stopped_at[slot]) continue;
   size_t held = atomic_load(&work->current[slot]);
   long used = worker_cpu_ms(children[slot]);
   /* A worker that is runnable but not scheduled - the host is
    * oversubscribed - has an unchanged tick count for as long as it is
    * starved, and was killed as hung at EXPORT_HUNG_SECONDS. Starvation is
    * not a hang: state R means it wants a core, so keep the idle clock
    * starting now. A worker blocked or spinning without CPU still ages out. */
   if (worker_runnable(children[slot])) busy_at[slot] = now;
   else if (used != cpu_ms[slot]) {cpu_ms[slot] = used;busy_at[slot] = now;}
   long since = atomic_load(&work->since[slot]);
   long cpu_since = atomic_load(&work->cpu_since[slot]);
   if (held != SIZE_MAX && report && now - since >= 60)
    fprintf(progress, "AOT load active %s: %ld s, %ld ms CPU\n", units[held]->path, now - since, used);
   long idle = now - (busy_at[slot] > since ? busy_at[slot] : since);
   bool budget = verification_only && load_cpu_seconds && cpu_since >= 0 &&
                 used >= cpu_since && used - cpu_since >= (long)load_cpu_seconds * 1000;
   if (held != SIZE_MAX && (budget || idle >= EXPORT_HUNG_SECONDS)) {
    char reason[96];
    if (budget)
     snprintf(reason, sizeof(reason), "load CPU budget exceeded: %u seconds", load_cpu_seconds);
    else
     snprintf(reason, sizeof(reason), "load used no CPU for %d s", EXPORT_HUNG_SECONDS);
    /* Claim this still-active load before stopping its worker. If it already
     * finished, its row is kept; a raced successor is recovered by the reaper. */
    if (!atomic_compare_exchange_strong(&work->current[slot], &held, SIZE_MAX)) continue;
    kill(children[slot], SIGKILL);
    record_stopped_load(work, units[held], held, directory, diagnostic_arm, reason, budget);
    stopped_at[slot] = now;
    replace = 1;
    continue;
   }
   ++active;
  }
  int pending = atomic_load(&work->next) < length ||
                atomic_load(&work->retry_next) < atomic_load(&work->retry_count);
  if (replace && pending) {
   unsigned slot = 0;
   while (slot < jobs && children[slot]) ++slot;
   if (slot < jobs) {
    pid_t replacement = fork();
    if (replacement < 0) atomic_store(&work->result, 1);
    else if (!replacement) {
     fclose(loads);fclose(records);
     export_worker(work, slot, units, length, directory, diagnostic_arm, load);
    } else {
     children[slot] = replacement;
     stopped_at[slot] = 0;cpu_ms[slot] = busy_at[slot] = now;
     ++active;
    }
   }
  }
  if (report) fflush(progress);
  if (!active) {
   bool draining = false;
   for (unsigned slot = 0; slot < jobs; ++slot)
    draining |= children[slot] && stopped_at[slot];
   if (draining) {usleep(20000);continue;}
   if (pending) atomic_store(&work->result, 1);
   break;
  }
  /* A replacement is forked as soon as its slot frees, so the wait only has
   * to be short enough to notice: a lost load costs one poll, not a second. */
  if (!child) usleep(20000);
 }
 char path[2048];
 snprintf(path, sizeof(path), "%s/workers.csv", directory);
 FILE *timing = fopen(path, "w");
 if (timing) fprintf(timing, "object,worker,load_started_ns,load_finished_ns\n");
 else atomic_store(&work->result, 1);
 for (index = 0; index < length; ++index) {
  if (join_part(loads, directory, "loads", index) ||
      join_part(records, directory, "objects", index)) {
   /* A plan entry with no load part is an object the batch never attempted:
    * state it as such, so a reader counts it instead of finding a shorter
    * plan than the census it belongs to (census 2026-11-15: 7,688 planned
    * objects had no row, and the join said nothing). */
   for (size_t i = 0; i < count; ++i) {
    if (entries[i].object != units[index]) continue;
    fprintf(loads, "%s,pipeline_bug,%d,0,entry-%zu,0,", entries[i].target, -ETIME, i);
    csv_text(loads, "load never attempted");
    if (diagnostic_arm) { fputc(',', loads); csv_text(loads, ""); }
    fputs(",0,0\n", loads);
   }
   atomic_store(&work->result, 1);
  }
  if (timing && join_part(timing, directory, "timing", index)) atomic_store(&work->result, 1);
 }
 if (timing && fclose(timing)) atomic_store(&work->result, 1);
 if (atomic_load(&work->done) != length)
  fprintf(stderr, "export load parts written: %zu of %zu\n",
          atomic_load(&work->done), length);
 int result = atomic_load(&work->result);
 munmap(work, sizeof(*work));free(units);free(children);free(retried);
 return result;
}

/* Export does not attach programs. Native component entry contexts still
 * use their source BTF arguments; changing them to syscall contexts would
 * replace typed native pointers with unrelated syscall-buffer arguments.
 *
 * Concurrent loads also multiply the kernel's verifier state, charged to
 * the guest's own memory. Each load in flight held about 1.2 GiB of
 * unreclaimable slab at the OOM killer in the 02-network export: with
 * four workers (4,095 MiB guest) it fired 26 times and lost 2 objects;
 * with three it fired 17 times and still lost one, that guest's
 * `slab_unreclaimable` standing at 3.6 GiB of 4,095 MiB with 16 MiB
 * free. The 2026-11-15 isolation census put the per-load share higher
 * still: two workers in a 4,095 MiB guest reached 3.73 GiB of
 * unreclaimable slab, so the OOM killer took a load worker 26 times in
 * one batch and every worker of that batch died. A lost load is a
 * pipeline failure, not a verdict, so the cap leaves each load the
 * measured share of 1536 MiB: two loads in a 4096 MiB guest, as that
 * census ran them. A 6144 MiB guest reports 6143 MiB of MemTotal, and
 * the divisor still divides down to its three loads; 3072 was never a
 * measurement and gave that guest one worker, which attempted 3 of 2016
 * objects before its timeout (census 2026-11-16). */
static unsigned export_workers(unsigned requested, unsigned long guest_mib)
{
	unsigned fits = (unsigned)(guest_mib / 1536);
	unsigned jobs = requested ? requested : (unsigned)sysconf(_SC_NPROCESSORS_ONLN);
	if (fits && jobs > fits) jobs = fits;
	return jobs;
}

#ifndef IMAGE_EXPORT_NO_MAIN
int main(int argc, char **argv)
{
	/* This program admits and exports build artifacts and creates no link, so it
	 * is not the runtime publication path: every definition takes the one trusted
	 * load here, as the image requires. image_link.c defaults the opposite way
	 * because for it publication is the whole job. */
	progress = fopen("/dev/console", "we");
	if (progress) setvbuf(progress, NULL, _IONBF, 0);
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

	if (argc > 1 && !strcmp(argv[1], "--private-prototypes")) {
		private_prototypes = true;verification_only = true;rejection_log_level = 5;--argc;++argv;
	}
	if (argc > 1 && !strcmp(argv[1], "--verify-only")) {
		verification_only = true;rejection_log_level = 5;--argc;++argv;
	}
	if (argc > 2 && !strcmp(argv[1], "--verifier-log-level")) {
		verification_log_level = strtoul(argv[2], NULL, 0);argc -= 2;argv += 2;
	}
	if (argc > 1 && !strcmp(argv[1], "--dump-jited")) {
		verification_only = true;dump_jited = true;--argc;++argv;
	}
	/* Both passes of one definition, kept side by side: the verified load the
	 * census asks for, and the trusted load the image uses. */
	if (argc > 1 && !strcmp(argv[1], "--dump-jited-pair")) {
		verification_only = true;dump_jited = dump_jited_pair = true;--argc;++argv;
	}
	if (argc > 2 && !strcmp(argv[1], "--load-cpu-seconds")) {
		load_cpu_seconds = strtoul(argv[2], NULL, 10);argc -= 2;argv += 2;
	}
	if (argc != 3 && argc != 4) {
		fprintf(stderr, "usage: %s [--verify-only|--private-prototypes|--dump-jited|--dump-jited-pair] plan.tsv output-directory [load-jobs]\n", argv[0]);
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
	fprintf(loads, "function,tier,load_error,verified_error,program,verifier_log_level,rejection%s,bodies,log_truncated,diagnostic_scope,prototype_functions,prototype_entry_changed\n",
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
	unsigned long pages = (unsigned long)sysconf(_SC_PHYS_PAGES)*sysconf(_SC_PAGE_SIZE);
	unsigned jobs = export_workers(argc == 4 ? strtoul(argv[3], NULL, 10) : 1, pages >> 20);
	/* Verify-only takes the parallel path even for one worker: it is the path
	 * that retries a killed load and states a plan entry that never loaded.
	 * The serial path loads in the parent, so one OOM kill there loses every
	 * object after it without a row (census 2026-11-15: 7,688 entries). */
	if (jobs > 1 || verification_only)
		result = export_parallel(jobs, argv[2], loads, records, diagnostic_arm, export_object);
	else for (struct object *object = objects; object; object = object->next)
		result |= export_object(object, argv[2], loads, records, diagnostic_arm, NULL);
	btf__free(types);
	fclose(records);
	return result;
}
#endif
