/* tools/difftest/replay.c - replay a trace through one pipe adapter.
 * SPDX-License-Identifier: MIT
 *
 * Usage: difftest-replay --adapter NAME < trace.txt > log.txt
 *        difftest-replay --adapter NAME --compare-other O.log < trace.txt > log.txt
 *
 * Prints one line per trace operation, identical for identical behavior:
 *   <op field> <ret> <errno> <crc32(bytes actually moved)> <pollmask>
 * `--compare-other` diffs the produced log against O.log and exits 1 at the
 * first byte-level divergence (reporting it) instead of printing the log.
 * Exit status: 0 ok / no divergence, 1 divergence or usage error. */
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <string.h>

#include "adapter.h"

#define MAX_LINE 256
#define BUFSZ   65536

/* Deterministic CRC-32 (reflected, poly 0xEDB88320). */
static uint32_t crc_table[256];
static int crc_ready;

static void crc_init(void)
{
	uint32_t i, j, c;

	for (i = 0; i < 256; i++) {
		c = i;
		for (j = 0; j < 8; j++)
			c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
		crc_table[i] = c;
	}
	crc_ready = 1;
}

static uint32_t crc32_bytes(const void *p, size_t n)
{
	const unsigned char *b = p;
	uint32_t c = 0xFFFFFFFFu;
	size_t i;

	if (!crc_ready)
		crc_init();
	for (i = 0; i < n; i++)
		c = (c >> 8) ^ crc_table[(c ^ b[i]) & 0xFF];
	return c ^ 0xFFFFFFFFu;
}

/* Provided by the lane C/Z object on the link line; weak so it is optional. */
extern const struct pipe_adapter *difftest_component_adapter(void)
	__attribute__((weak));

static const struct pipe_adapter *pick(const char *name)
{
	if (!strcmp(name, "linux"))
		return difftest_linux_adapter();
	if (!strcmp(name, "buggy"))
		return difftest_buggy_adapter();
	if (!strcmp(name, "component")) {
		if (difftest_component_adapter)
			return difftest_component_adapter();
		fprintf(stderr, "adapter 'component' not linked in\n");
		return NULL;
	}
	fprintf(stderr, "unknown adapter '%s'\n", name);
	return NULL;
}

/* syscall-style call with errno normalized: return value + errno out. */
static long do_write(const struct pipe_adapter *a, void *st,
		     const void *buf, size_t len, int *err)
{
	long r;

	errno = 0;
	r = a->write(st, buf, len);
	*err = r < 0 ? errno : 0;
	return r;
}

static long do_read(const struct pipe_adapter *a, void *st, void *buf,
		    size_t len, int nonblock, int *err)
{
	long r;

	errno = 0;
	r = a->read(st, buf, len, nonblock);
	*err = r < 0 ? errno : 0;
	return r;
}

static int do_poll(const struct pipe_adapter *a, void *st)
{
	return a->poll(st);
}

static int first_divergence(FILE *out, FILE *other, char *outline,
			    char *othline)
{
	unsigned lineno = 0;

	while (1) {
		char *o = fgets(outline, MAX_LINE, out);
		char *t = fgets(othline, MAX_LINE, other);

		if (!o && !t)
			return 0;
		lineno++;
		if (!o || !t || strcmp(outline, othline)) {
			printf("DIVERGENCE line %u\n", lineno);
			printf("  lhs: %s", o ? outline : "<eof>\n");
			printf("  rhs: %s", t ? othline : "<eof>\n");
			return 1;
		}
	}
}

int main(int argc, char **argv)
{
	const struct pipe_adapter *a = NULL;
	const char *other_path = NULL;
	char line[MAX_LINE], outline[MAX_LINE], othline[MAX_LINE];
	char opfield[32], arg[16];
	unsigned char *buf = NULL;
	void *st;
	FILE *out = stdout, *other = NULL;
	int rc = 0, i;

	/* A write with the read end closed must return EPIPE, not kill us. */
	signal(SIGPIPE, SIG_IGN);
	for (i = 1; i < argc; i++) {
		if (!strcmp(argv[i], "--adapter") && i + 1 < argc)
			a = pick(argv[++i]);
		else if (!strcmp(argv[i], "--compare-other") && i + 1 < argc)
			other_path = argv[++i];
		else {
			fprintf(stderr, "usage: %s --adapter NAME "
				"[--compare-other LOG] < trace\n", argv[0]);
			return 1;
		}
	}
	if (!a)
		return 1;

	buf = malloc(BUFSZ);
	st = a->open();
	if (!buf || !st) {
		perror("setup");
		return 1;
	}

	if (other_path) {
		other = fopen(other_path, "r");
		if (!other) {
			perror(other_path);
			return 1;
		}
		out = tmpfile();
		if (!out) {
			perror("tmpfile");
			return 1;
		}
	}

	while (fgets(line, sizeof(line), stdin)) {
		size_t len;
		int nonblock = 0, err = 0, mask = 0;
		long ret;
		char extra[16] = "";

		if (line[0] == '#' || line[0] == '\n')
			continue;
		len = 0;
		err = 0;
		mask = 0;
		if (line[0] == 'C') {
			int which = line[1] == 'R' ? DT_END_READ : DT_END_WRITE;
			a->close_end(st, which);
			fprintf(out, "%-5s %6d %3d %08x %08x\n",
				which == DT_END_READ ? "CR" : "CW", 0, 0,
				0u, 0u);
			continue;
		}
		if (line[0] == 'W') {
			if (sscanf(line, "%31s %zu", opfield, &len) != 2)
				continue;
			if (len > BUFSZ)
				len = BUFSZ;
			memset(buf, 'W' + (int)(len & 7), len);
			ret = do_write(a, st, buf, len, &err);
			snprintf(extra, sizeof(extra), "%s", "W");
		} else if (line[0] == 'R') {
			if (sscanf(line, "%31s %zu %15s", opfield, &len, arg) != 3)
				arg[0] = 0;
			nonblock = arg[0] == 'n';
			if (len > BUFSZ)
				len = BUFSZ;
			memset(buf, 0xAA, len);
			ret = do_read(a, st, buf, len, nonblock, &err);
			snprintf(extra, sizeof(extra), "%s",
				 nonblock ? "R nb" : "R");
		} else if (line[0] == 'P') {
			mask = do_poll(a, st);
			ret = 0;
			snprintf(extra, sizeof(extra), "%s", "P");
		} else {
			continue;
		}
		{
			uint32_t crc = 0;

			if ((line[0] == 'W' || line[0] == 'R') && ret > 0)
				crc = crc32_bytes(buf, (size_t)ret);
			fprintf(out, "%-5s %6ld %3d %08x %08x\n", extra, ret,
				err, crc, (unsigned)mask);
		}
	}

	if (other) {
		rewind(out);
		rc = first_divergence(out, other, outline, othline);
	}

	if (fflush(out) == EOF)
		rc = 1;
	return rc;
}
