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
 * usage: tworead <trace file> <out dir> <tag> <repetitions>
 * Prints one line per repetition: "<tag> <i> <first> <second>" where each is the
 * count of "[LOST EVENTS]" occurrences in that read.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define CHUNK (1u << 20)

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

int main(int argc, char **argv)
{
	const char *path, *dir, *tag;
	int reps, fd, i;
	char *buffer;
	char out[512];

	if (argc != 5) {
		fprintf(stderr, "usage: %s <trace file> <out dir> <tag> <reps>\n", argv[0]);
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
		ssize_t first, second;
		long lost_first = 0, lost_second = 0;

		lseek(fd, 0, SEEK_SET);
		first = read(fd, buffer, CHUNK);
		if (first > 0)
			lost_first = count_lost(buffer, (size_t)first);

		/* The second read, same description: this is the state the two
		 * bodies disagree about. */
		second = read(fd, buffer, CHUNK);
		if (second > 0)
			lost_second = count_lost(buffer, (size_t)second);

		printf("%s %d %ld %ld\n", tag, i, lost_first, lost_second);
		fflush(stdout);

		snprintf(out, sizeof(out), "%s/%s-%d.txt", dir, tag, i);
		if (first <= 0 && second <= 0) {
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
	return 0;
}