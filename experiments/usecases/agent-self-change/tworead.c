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
#define CHUNK 8192u

static long count_lost(const char *text, size_t length)
{
	long n = 0;
	const char *p = text;

	while ((p = memmem(p, length - (p - text), "[LOST EVENTS]", 13))) {
		++n;
		p += 13;
	}
	return n;
}

/* Read to EOF, counting the indication across every chunk. Returns the count.
 * Errno other than EAGAIN means the pass is over as far as this probe cares. */
static long drain(int fd, char *buffer)
{
	long total = 0;

	for (;;) {
		ssize_t n = read(fd, buffer, CHUNK);
		if (n <= 0)
			break;
		total += count_lost(buffer, (size_t)n);
	}
	return total;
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
	buffer = malloc(CHUNK);
	if (!buffer)
		return 1;

	/* One open for the whole run: the iterator lives in the file description,
	 * so every read below advances the same one. */
	fd = open(path, O_RDONLY);
	if (fd < 0) {
		perror(path);
		return 1;
	}
	for (i = 0; i < reps; ++i) {
		ssize_t n;
		long lost_first = 0, lost_second = 0;

		/* One chunk per pass, NO rewind: the reader stays behind the
		 * writer by construction, which is the only state in which the
		 * writer can lap the iterator and rb_iter_reset can set
		 * missed_events. Measured both ways (jobs 940, 941): draining to
		 * EOF keeps the iterator at the head, so a 20 ms pause adds ~160
		 * entries to a 2,318-entry buffer and never laps it; that shape
		 * reported 0 on both sides while a single full read taken just
		 * before reported 1 at the buffer's tail.
		 *
		 * Two chunks per repetition keeps the per-pass pair the two
		 * bodies differ about: under the buggy body the first chunk
		 * reports and clears, the second reports nothing. */
		n = read(fd, buffer, CHUNK);
		if (n > 0)
			lost_first = count_lost(buffer, (size_t)n);

		{
			struct timespec pause = {0, 20 * 1000 * 1000};
			nanosleep(&pause, NULL);
		}

		n = read(fd, buffer, CHUNK);
		if (n > 0)
			lost_second = count_lost(buffer, (size_t)n);

		printf("%s %d %ld %ld\n", tag, i, lost_first, lost_second);
		fflush(stdout);

		snprintf(out, sizeof(out), "%s/%s-%d.txt", dir, tag, i);
		if (!lost_first && !lost_second) {
			/* Nothing was read; leave a marker so the host can tell an
			 * empty buffer from a probe that never ran. */
			int marker = open(out, O_WRONLY | O_CREAT | O_TRUNC, 0644);
			if (marker >= 0) {
				static const char empty[] = "# EMPTY\n";
				if (write(marker, empty, sizeof(empty) - 1) < 0)
					perror(out);
				close(marker);
			}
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