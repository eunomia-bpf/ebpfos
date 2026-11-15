/* Two reads through one open file description, and whether each reported the
 * lost-events indication.
 *
 * The defect this exists to show is a read-then-clear in
 * ring_buffer_iter_dropped (kernel/trace/ring_buffer.c):
 *
 *   buggy:  bool ret = iter->missed_events != 0; iter->missed_events = 0;
 *           return ret;
 *   fixed:  return iter->missed_events != 0;   (+ clear in rb_iter_reset)
 *
 * Reading the trace file walks s_next -> trace_find_next_entry_inc, which peeks
 * each CPU's iterator (trace.c:2360) and prints "CPU:%d [LOST EVENTS]"
 * (trace.c:3199-3204). Under the buggy body the first read consumes the
 * indication; under the fixed body it survives until the iterator resets.
 *
 * So the probe does one open, reads a full buffer twice, and records which read
 * printed the line. Reads use the same file description, hence the same trace
 * iterator, which is the state the two bodies differ on. A second open would
 * start a fresh iterator and hide the difference (that is what job 931/932/933
 * measured: 0-2 hits in 10-30 independent opens, no stable direction).
 *
 * usage: tworead <trace file> <out dir> <tag> <repetitions> [cgroup]
 * Prints one line per repetition: "<tag> <i> <first> <second>" where each is the
 * count of "[LOST EVENTS]" occurrences in that read, and a final
 * "<tag> scope <path>" line naming the cgroup the process is actually in.
 *
 * The scope line is not decoration. The whole claim is that one cgroup's tasks
 * run the published body and another's do not; if the reader silently stayed in
 * the root cgroup the two sides would be identical for a reason that has nothing
 * to do with the bodies. Reading /proc/self/cgroup makes each side prove its own
 * scope instead of relying on the absence of an error message.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

/* A read smaller than the buffer, so consuming it takes several calls and the
 * writer can pass the iterator's head between them. One 1 MiB read drained a
 * 32 KB buffer in a single pass and never produced the indication (job 934:
 * every repetition reported 0 and 0). */
/* One s_next chain per step: small enough that a step reports the first
 * indication it meets rather than consuming a whole buffer. */
/* Small on purpose: a read CONSUMES the entries it returns, so a large step both
 * advances the iterator and empties the buffer the writer needs to fill in order
 * to lap it. 512 bytes is a few dozen entries -- negligible against a writer
 * producing ~6,600 entries/s. */
#define STEP 512u

/* Count "[LOST EVENTS]" occurrences and append the CPU number of each to `cpus`
 * as a comma-joined list, so a repeated report from one CPU is visible. */
static long count_lost(const char *text, size_t length, char *cpus, size_t room)
{
	char *const base = cpus;
	long n = 0;
	const char *p = text;

	while ((p = memmem(p, length - (p - text), "[LOST EVENTS]", 13))) {
		const char *cpu = p;
		int value = -1;

		/* The line is "CPU:%d [LOST EVENTS]". Step back over the space
		 * and the digits, then require the literal "CPU:" before them. */
		if (cpu > text && cpu[-1] == ' ')
			--cpu;
		{
			const char *end = cpu;
			while (cpu > text && cpu[-1] >= '0' && cpu[-1] <= '9')
				--cpu;
			if (cpu > text && cpu[-1] == ':' && cpu - text >= 4 &&
			    !memcmp(cpu - 4, "CPU:", 4) && end > cpu) {
				char digits[16];
				size_t len = (size_t)(end - cpu);
				if (len < sizeof(digits)) {
					memcpy(digits, cpu, len);
					digits[len] = 0;
					value = atoi(digits);
				}
			}
		}
		if (value >= 0 && room > 8) {
			int wrote = snprintf(cpus, room, "%s%d",
			                    cpus == base ? "" : ",", value);
			if (wrote > 0 && (size_t)wrote < room) {
				cpus += wrote;
				room -= (size_t)wrote;
			}
		}
		++n;
		p += 13;
	}
	return n;
}

int main(int argc, char **argv)
{
	const char *path, *dir, *tag;
	int reps, fd, i;
	char *buffer;
	char out[512];

	if (argc < 5 || argc > 6) {
		fprintf(stderr, "usage: %s <trace file> <out dir> <tag> <reps> [cgroup]\n", argv[0]);
		return 2;
	}
	path = argv[1];
	dir = argv[2];
	tag = argv[3];
	reps = atoi(argv[4]);
	buffer = malloc(STEP);
	if (!buffer)
		return 1;

	/* One open for the whole run: the iterator lives in the file description,
	 * so every read below advances the same one. */
	fd = open(path, O_RDONLY);
	if (fd < 0) {
		perror(path);
		return 1;
	}
	/* What the fix changes, from the code:
	 *
	 *   __find_next_entry (trace.c:2376) holds ONE `lost_events` for its
	 *   whole per-CPU loop and lets peek_next_entry overwrite it for each
	 *   CPU (trace.c:2360); only the CPU with the smallest timestamp keeps
	 *   its value (`next_lost`).
	 *
	 * So buggy-vs-fixed is not "a line appears" -- both print one. Buggy
	 * also CLEARS iter->missed_events as it reports, so a CPU that reports
	 * and then loses the timestamp race has nothing left to report next
	 * step. Fixed leaves the flag set, so that CPU reports again once it
	 * wins. The observable is therefore a REPEAT report from one CPU.
	 *
	 * Each step is one small read, which is one s_next chain over the CPUs;
	 * the CPU named in each report is recorded so repeats are visible.
	 */
	/* The pair must straddle a RESET, in this order:
	 *
	 *   1. pause long enough for the writer to lap the iterator;
	 *   2. read -> rb_iter_head_event takes the reset path (head > commit-8),
	 *      sets missed_events, and returns NULL. __find_next_entry then
	 *      reports 0 for BOTH bodies, because `if (ent && ...)` never
	 *      updates next_lost for a NULL event -- which is why every
	 *      pause-first read in jobs 948/947 read 0 on both sides;
	 *   3. read again immediately, with no pause. The iterator is no longer
	 *      passed, so this peek returns a real event and its dropped()
	 *      answer is carried out. Fixed body: missed_events is still set,
	 *      so this step reports 1. Buggy body: step 2's dropped() already
	 *      cleared it, so this step reports 0.
	 *
	 * So `<second>` is the discriminator and `<first>` is the setup.
	 */
	for (i = 0; i < reps; ++i) {
		ssize_t n;
		char cpus[64] = "";
		char cpus2[64] = "";
		long first = 0, second = 0;
		struct timespec rest = {0, 200 * 1000 * 1000};

		nanosleep(&rest, NULL);

		n = read(fd, buffer, STEP);
		if (n > 0)
			first = count_lost(buffer, (size_t)n, cpus, sizeof(cpus));

		n = read(fd, buffer, STEP);
		if (n > 0)
			second = count_lost(buffer, (size_t)n, cpus2, sizeof(cpus2));

		printf("%s %d %ld %s\n", tag, i, second, cpus2[0] ? cpus2 : "-");
		fflush(stdout);

		if (first != second)
			printf("%s %d setup %ld\n", tag, i, first);
		if (first || second)
			;

		/* The pause must exceed the buffer's TURNOVER time, or the writer
		 * never writes more than the buffer holds and the reader is never
		 * passed. Arithmetic from the run's own counters, which is why
		 * every earlier pause failed:
		 *
		 *   8 KB buffer holds 690 entries; 15,816 written in ~2.4 s
		 *   -> ~6,600 entries/s -> a full turnover takes ~105 ms.
		 *
		 * A 50 ms pause let the writer add ~330 entries to a 690-entry
		 * buffer, half a lap (job 946), and at 32 KB it added ~330 to
		 * 2,300, a seventh (job 945). 200 ms guarantees ~1,300 entries
		 * against 690, i.e. a lap and a half, so rb_iter_head_event
		 * reaches `iter->head > commit - 8` and sets missed_events. */
		{
			struct timespec rest = {0, 200 * 1000 * 1000};
			nanosleep(&rest, NULL);
		}
		

	}
	close(fd);
	free(buffer);

	if (argc > 5) {
		/* Report what the kernel says this process's cgroup is, now, at the
		 * end of the reads. */
		char line[512];
		FILE *self = fopen("/proc/self/cgroup", "r");
		while (self && fgets(line, sizeof(line), self)) {
			char *nl = strchr(line, '\n');
			if (nl)
				*nl = 0;
			printf("%s scope %s\n", tag, line);
			fflush(stdout);
		}
		if (self)
			fclose(self);
	}
	return 0;
}