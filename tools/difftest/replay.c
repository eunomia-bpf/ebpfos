/* tools/difftest/replay.c - replay a trace through one adapter.
 * SPDX-License-Identifier: MIT
 *
 * Usage: difftest-replay --kind KIND --adapter NAME < trace.txt > log.txt
 *        difftest-replay --kind KIND --adapter NAME --compare-other O.log \
 *            < trace.txt
 *
 * KIND is eventfd | block (default eventfd). Prints one line per operation:
 *
 *   <op> <ret> <errno> <crc32-of-moved-bytes> <pollmask>
 *
 * and, for every read/write that produced bytes, the raw emitted byte
 * stream as `D<stream-offset> <hex>` lines. Both sides of a differential run
 * derive identical payloads from the seed in the trace header, so the
 * complete byte stream is compared, not just one checksum per operation.
 *
 * `--compare-other` reruns the trace and diffs the produced log against
 * O.log, printing the first divergence and exiting 1. Without it the log is
 * printed to stdout. Exit status 0 ok / no divergence, 1 otherwise. */
#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "adapter.h"
#include "block_adapter.h"
#include "char_adapter.h"
#include "net_adapter.h"
#include "common.h"
#include "eventfd_adapter.h"

#define MAX_LINE 256
#define BUFSZ   65536

enum kind { K_PIPE, K_EVENTFD, K_BLOCK, K_CHAR, K_NET };

/* Optional lane Z / M1 / M3 objects; weak so their absence is clean. */
extern const struct eventfd_adapter *difftest_component_eventfd_adapter(void)
	__attribute__((weak));
extern const struct block_adapter *difftest_component_block_adapter(void)
	__attribute__((weak));
extern const struct pipe_adapter *difftest_component_adapter(void)
	__attribute__((weak));
extern const struct char_adapter *difftest_component_char_adapter(void)
	__attribute__((weak));
extern const struct net_adapter *difftest_component_net_adapter(void)
	__attribute__((weak));

static const struct eventfd_adapter *eventfd_adapter(const char *n)
{
	if (!strcmp(n, "linux"))
		return difftest_linux_eventfd_adapter();
	if (!strcmp(n, "buggy"))
		return difftest_buggy_eventfd_adapter();
	if (!strcmp(n, "component") && difftest_component_eventfd_adapter)
		return difftest_component_eventfd_adapter();
	fprintf(stderr, "unknown eventfd adapter '%s'\n", n);
	return NULL;
}

static const struct block_adapter *block_adapter(const char *n)
{
	if (!strcmp(n, "linux"))
		return difftest_linux_block_adapter();
	if (!strcmp(n, "buggy"))
		return difftest_buggy_block_adapter();
	if (!strcmp(n, "component") && difftest_component_block_adapter)
		return difftest_component_block_adapter();
	fprintf(stderr, "unknown block adapter '%s'\n", n);
	return NULL;
}

static const struct pipe_adapter *pipe_adapter(const char *n)
{
	if (!strcmp(n, "linux"))
		return difftest_linux_adapter();
	if (!strcmp(n, "buggy"))
		return difftest_buggy_adapter();
	if (!strcmp(n, "component") && difftest_component_adapter)
		return difftest_component_adapter();
	fprintf(stderr, "unknown pipe adapter '%s'\n", n);
	return NULL;
}

static const struct char_adapter *char_adapter(const char *n)
{
	if (!strcmp(n, "linux"))
		return difftest_linux_char_adapter();
	if (!strcmp(n, "buggy"))
		return difftest_buggy_char_adapter();
	if (!strcmp(n, "component") && difftest_component_char_adapter)
		return difftest_component_char_adapter();
	fprintf(stderr, "unknown char adapter '%s'\n", n);
	return NULL;
}

static const struct net_adapter *net_adapter(const char *n)
{
	if (!strcmp(n, "linux"))
		return difftest_linux_net_adapter();
	if (!strcmp(n, "buggy"))
		return difftest_buggy_net_adapter();
	if (!strcmp(n, "component") && difftest_component_net_adapter)
		return difftest_component_net_adapter();
	fprintf(stderr, "unknown net adapter '%s'\n", n);
	return NULL;
}

/* Byte-stream dump helper: emits `D<off> <hex>` lines for n bytes and
 * advances *off, so identical streams produce identical lines regardless of
 * where the boundaries between operations fall. */
static long stream_off;

static void dump_bytes(FILE *out, const void *p, size_t n)
{
	dt_log_bytes(out, (unsigned)stream_off, p, n);
	stream_off += (long)n;
}

static void log_op(FILE *out, const char *op, long ret, int err,
		   uint32_t crc, unsigned mask)
{
	fprintf(out, "%-5s %6ld %3d %08x %08x\n", op, ret, err, crc, mask);
}

/* ---- per-kind replays -------------------------------------------------- */
/* Phase-1 pipe replay, kept so lane C and the original coverage stay
 * reachable; the produced byte stream is now captured like the others. */
static void run_pipe(const struct pipe_adapter *a, char **ln, int n,
		     uint64_t seed, FILE *out)
{
	unsigned char *buf = malloc(BUFSZ);
	void *st = a->open();
	int i;

	stream_off = 0;
	for (i = 0; i < n; i++) {
		size_t len;
		int err = 0, nb = 0, mask = 0;
		long ret = 0;
		uint32_t crc = 0;
		char arg[16] = "";
		const char *op = "?";

		if (ln[i][0] == 'C') {
			a->close_end(st, ln[i][1] == 'R' ? DT_END_READ
							 : DT_END_WRITE);
			log_op(out, ln[i][1] == 'R' ? "CR" : "CW", 0, 0, 0, 0);
			continue;
		}
		if (ln[i][0] == 'W') {
			if (sscanf(ln[i], "%*s %zu", &len) != 1)
				continue;
			if (len > BUFSZ)
				len = BUFSZ;
			dt_payload(seed, (unsigned)i, buf, len);
			errno = 0;
			ret = a->write(st, buf, len);
			err = ret < 0 ? errno : 0;
			if (ret > 0)
				crc = dt_crc32(buf, (size_t)ret);
			op = "W";
		} else if (ln[i][0] == 'R') {
			if (sscanf(ln[i], "%*s %zu %15s", &len, arg) != 2)
				arg[0] = 0;
			nb = arg[0] == 'n';
			if (len > BUFSZ)
				len = BUFSZ;
			memset(buf, 0xAA, len);
			errno = 0;
			ret = a->read(st, buf, len, nb);
			err = ret < 0 ? errno : 0;
			if (ret > 0) {
				crc = dt_crc32(buf, (size_t)ret);
				dump_bytes(out, buf, (size_t)ret);
			}
			op = nb ? "R nb" : "R";
		} else if (ln[i][0] == 'P') {
			mask = (unsigned)a->poll(st);
			op = "P";
		} else {
			continue;
		}
		log_op(out, op, ret, err, crc, mask);
	}
}

static void run_eventfd(const struct eventfd_adapter *a, char **ln, int n,
			uint64_t seed, FILE *out)
{
	unsigned char buf[BUFSZ];
	(void)seed;		/* eventfd writes carry explicit values */
	void *st = NULL;
	int i;

	stream_off = 0;
	for (i = 0; i < n; i++) {
		int err = 0, nb = 0, sem = 0, mask = 0;
		long ret = 0;
		uint32_t crc = 0;
		unsigned long long val = 0;
		char arg[16] = "";
		const char *op = "?";

		if (ln[i][0] == 'O') {
			if (sscanf(ln[i], "%*s %d", &sem) != 1)
				sem = 0;
			errno = 0;
			st = a->open(sem);
			if (!st)
				err = errno;
			ret = st ? 0 : -1;
			op = "O";
		} else if (ln[i][0] == 'W') {
			if (sscanf(ln[i], "%*s %llu %15s", &val, arg) != 2)
				arg[0] = 0;
			nb = arg[0] == 'n';
			memcpy(buf, &val, 8);
			errno = 0;
			ret = a->write(st, buf, 8, nb);
			err = ret < 0 ? errno : 0;
			if (ret > 0)
				crc = dt_crc32(buf, (size_t)ret);
			op = nb ? "W nb" : "W";
		} else if (ln[i][0] == 'R') {
			if (sscanf(ln[i], "%*s %15s", arg) != 1)
				arg[0] = 0;
			nb = arg[0] == 'n';
			memset(buf, 0xAA, 8);
			errno = 0;
			ret = a->read(st, buf, 8, nb);
			err = ret < 0 ? errno : 0;
			if (ret > 0) {
				crc = dt_crc32(buf, (size_t)ret);
				dump_bytes(out, buf, (size_t)ret);
			}
			op = nb ? "R nb" : "R";
		} else if (ln[i][0] == 'P') {
			mask = (unsigned)a->poll(st);
			op = "P";
		} else if (ln[i][0] == 'X') {
			a->close_body(st);
			st = NULL;
			op = "X";
		} else {
			continue;
		}
		log_op(out, op, ret, err, crc, mask);
	}
}

static void run_block(const struct block_adapter *a, char **ln, int n,
		      uint64_t seed, FILE *out)
{
	unsigned char *buf = malloc(BUFSZ);
	void *st;
	int i;

	stream_off = 0;
	errno = 0;
	st = a->open();
	log_op(out, "INIT", st ? 0 : -1, st ? 0 : errno, 0, 0);

	for (i = 0; i < n; i++) {
		long off, ret = 0;
		size_t len = 0;
		int err = 0;
		uint32_t crc = 0;
		const char *op = "?";

		if (ln[i][0] == 'W') {
			if (sscanf(ln[i], "%*s %ld %zu", &off, &len) != 2)
				continue;
			if (len > BUFSZ)
				len = BUFSZ;
			dt_payload(seed, (unsigned)i, buf, len);
			errno = 0;
			ret = a->write(st, off, buf, len);
			err = ret < 0 ? errno : 0;
			if (ret > 0)
				crc = dt_crc32(buf, (size_t)ret);
			op = "W";
		} else if (ln[i][0] == 'R') {
			if (sscanf(ln[i], "%*s %ld %zu", &off, &len) != 2)
				continue;
			if (len > BUFSZ)
				len = BUFSZ;
			memset(buf, 0xAA, len);
			errno = 0;
			ret = a->read(st, off, buf, len);
			err = ret < 0 ? errno : 0;
			if (ret > 0) {
				crc = dt_crc32(buf, (size_t)ret);
				dump_bytes(out, buf, (size_t)ret);
			}
			op = "R";
		} else if (ln[i][0] == 'F') {
			errno = 0;
			ret = a->flush(st);
			err = ret < 0 ? errno : 0;
			op = "F";
		} else if (ln[i][0] == 'X') {
			a->close(st);
			op = "X";
		} else {
			continue;
		}
		log_op(out, op, ret, err, crc, 0);
	}
}
static void run_char(const struct char_adapter *a, char **ln, int n,
		     uint64_t seed, FILE *out)
{
	unsigned char *buf = malloc(BUFSZ);
	void *st;
	int i;

	stream_off = 0;
	errno = 0;
	st = a->open(DT_DEV_NULL, DT_FL_RDWR);
	log_op(out, "INIT", st ? 0 : -1, st ? 0 : errno, 0, 0);

	for (i = 0; i < n; i++) {
		size_t len = 0, len2 = 0;
		long off = 0, ret = 0;
		int flags = 0, whence = 0, nb = 0, err = 0;
		uint32_t crc = 0;
		char arg[16] = "";
		const char *op = "?";

		if (ln[i][0] == 'O') {
			int dev = 0;

			if (sscanf(ln[i], "%*s %d %d", &dev, &flags) != 2)
				continue;
			errno = 0;
			st = a->open(dev, flags);
			err = st ? 0 : errno;
			ret = st ? 0 : -1;
			op = "O";
		} else if (ln[i][0] == 'W' || ln[i][0] == 'R') {
			if (sscanf(ln[i], "%*s %d %zu %15s", &flags, &len,
				   arg) < 2)
				continue;
			nb = arg[0] == 'n';
			if (len > BUFSZ)
				len = BUFSZ;
			if (ln[i][0] == 'W') {
				dt_payload(seed, (unsigned)i, buf, len);
				errno = 0;
				ret = a->write(st, buf, len, nb);
				err = ret < 0 ? errno : 0;
				if (ret > 0)
					crc = dt_crc32(buf, (size_t)ret);
				op = nb ? "W nb" : "W";
			} else {
				memset(buf, 0xAA, len);
				errno = 0;
				ret = a->read(st, buf, len, nb);
				err = ret < 0 ? errno : 0;
				if (ret > 0) {
					crc = dt_crc32(buf, (size_t)ret);
					dump_bytes(out, buf, (size_t)ret);
				}
				op = nb ? "R nb" : "R";
			}
		} else if (ln[i][0] == 'V' || ln[i][0] == 'U') {
			size_t lens[2];
			int is_r = ln[i][0] == 'V';

			if (sscanf(ln[i], "%*s %d %zu %zu", &flags, &len,
				   &len2) != 3)
				continue;
			if (!(is_r ? a->readv : a->writev)) {
				log_op(out, is_r ? "V" : "U", -1, EINVAL, 0, 0);
				continue;
			}
			if (len > BUFSZ)
				len = BUFSZ;
			if (len2 > BUFSZ - len)
				len2 = BUFSZ - len;
			lens[0] = len;
			lens[1] = len2;
			if (is_r) {
				memset(buf, 0xAA, len + len2);
				errno = 0;
				ret = a->readv(st, (char *)buf, lens, 2, 0);
				err = ret < 0 ? errno : 0;
				if (ret > 0) {
					crc = dt_crc32(buf, (size_t)ret);
					dump_bytes(out, buf, (size_t)ret);
				}
				op = "V";
			} else {
				dt_payload(seed, (unsigned)i, buf, len + len2);
				errno = 0;
				ret = a->writev(st, (char *)buf, lens, 2, 0);
				err = ret < 0 ? errno : 0;
				if (ret > 0)
					crc = dt_crc32(buf, (size_t)ret);
				op = "U";
			}
		} else if (ln[i][0] == 'S') {
			if (sscanf(ln[i], "%*s %ld %d", &off, &whence) != 2)
				continue;
			errno = 0;
			ret = a->lseek(st, off, whence);
			err = ret < 0 ? errno : 0;
			op = "S";
		} else if (ln[i][0] == 'X') {
			a->close(st);
			st = NULL;
			op = "X";
		} else {
			continue;
		}
		log_op(out, op, ret, err, crc, 0);
	}
}

/* Network-device replay. `O` picks the interface, the rest drive it, and each
 * line reports the observable it made (address, carrier, flags, tx count,
 * counters) so the first differing line is the divergence point. */
static void run_net(const struct net_adapter *a, char **ln, int n,
		    uint64_t seed, FILE *out)
{
	unsigned char mac[6];
	void *st = NULL;
	int if_sel = DT_NET_IF_DUMMY0;
	int i, started = 0;

	(void)seed;
	for (i = 0; i < n; i++) {
		unsigned a0 = 0, a1 = 0, a2 = 0, a3 = 0, a4 = 0, a5 = 0;
		uint64_t pkts = 0, bytes = 0;
		long ret = 0;
		int err = 0;
		uint32_t crc = 0;
		unsigned mask = 0;
		const char *op = "?";

		if (ln[i][0] == 'O' && ln[i][1] == ' ') {
			if (sscanf(ln[i], "%*s %u", &a0) != 1)
				continue;
			if_sel = (int)a0;
			continue;
		}
		if (ln[i][0] == 'I' && ln[i][1] == 'F') {
			if (sscanf(ln[i], "%*s %u", &a0) != 1)
				continue;
			a->close(st);
			st = NULL;
			if_sel = (int)a0;
			started = 0;
			op = "IF";
		} else if (!started) {
			errno = 0;
			st = a->init(if_sel);
			log_op(out, "INIT", st ? 0 : -1,
			       st ? 0 : errno, 0, 0);
			if (!st)
				return;
			started = 1;
			continue;
		} else if (ln[i][0] == 'A' && ln[i][1] == 'M') {
			if (sscanf(ln[i], "%*s %x:%x:%x:%x:%x:%x", &a0, &a1,
				   &a2, &a3, &a4, &a5) != 6)
				continue;
			mac[0] = (unsigned char)a0;
			mac[1] = (unsigned char)a1;
			mac[2] = (unsigned char)a2;
			mac[3] = (unsigned char)a3;
			mac[4] = (unsigned char)a4;
			mac[5] = (unsigned char)a5;
			errno = 0;
			ret = a->set_mac(st, mac);
			err = ret < 0 ? errno : 0;
			op = "AM";
		} else if (ln[i][0] == 'G' && ln[i][1] == 'M') {
			memset(mac, 0, sizeof(mac));
			errno = 0;
			ret = a->get_mac(st, mac);
			err = ret < 0 ? errno : 0;
			if (ret == 0) {
				crc = (uint32_t)mac[0] | (uint32_t)mac[1] << 8 |
				      (uint32_t)mac[2] << 16 |
				      (uint32_t)mac[3] << 24;
				mask = (unsigned)mac[4] << 8 | mac[5];
				dump_bytes(out, mac, 6);
			}
			op = "GM";
		} else if (ln[i][0] == 'S' && ln[i][1] == 'C') {
			if (sscanf(ln[i], "%*s %u", &a0) != 1)
				continue;
			errno = 0;
			ret = a->set_carrier(st, (int)a0);
			err = ret < 0 ? errno : 0;
			op = "SC";
		} else if (ln[i][0] == 'G' && ln[i][1] == 'C') {
			errno = 0;
			ret = a->get_carrier(st);
			err = ret < 0 ? errno : 0;
			op = "GC";
		} else if (ln[i][0] == 'S' && ln[i][1] == 'U') {
			if (sscanf(ln[i], "%*s %u", &a0) != 1)
				continue;
			errno = 0;
			ret = a->set_up(st, (int)a0);
			err = ret < 0 ? errno : 0;
			op = "SU";
		} else if (ln[i][0] == 'S' && ln[i][1] == 'P') {
			if (sscanf(ln[i], "%*s %u", &a0) != 1)
				continue;
			errno = 0;
			ret = a->set_promisc(st, (int)a0);
			err = ret < 0 ? errno : 0;
			op = "SP";
		} else if (ln[i][0] == 'G' && ln[i][1] == 'F') {
			errno = 0;
			ret = a->get_flags ? a->get_flags(st) : -1;
			err = ret < 0 ? errno : 0;
			op = "GF";
		} else if (ln[i][0] == 'G' && ln[i][1] == 'I') {
			errno = 0;
			ret = a->get_iflink ? a->get_iflink(st) : -1;
			err = ret < 0 ? errno : 0;
			op = "GI";
		} else if (ln[i][0] == 'T' && ln[i][1] == 'X') {
			unsigned len = 0, nf = 0;

			if (sscanf(ln[i], "%*s %u %u", &len, &nf) != 2)
				continue;
			errno = 0;
			ret = a->tx(st, len, nf);
			err = ret < 0 ? errno : 0;
			op = "TX";
		} else if (ln[i][0] == 'S' && ln[i][1] == 'T') {
			errno = 0;
			ret = a->get_stats(st, &pkts, &bytes);
			err = ret < 0 ? errno : 0;
			if (ret == 0) {
				fprintf(out, "STAT pkts=%llu bytes=%llu\n",
					(unsigned long long)pkts,
					(unsigned long long)bytes);
				crc = (uint32_t)pkts;
				mask = (unsigned)bytes;
			}
			op = "ST";
		} else if (ln[i][0] == 'X') {
			a->close(st);
			st = NULL;
			op = "X";
		} else {
			continue;
		}
		log_op(out, op, ret, err, crc, mask);
	}
	if (st)
		a->close(st);
}

/* ---- trace loading ----------------------------------------------------- */

static char **load_trace(FILE *in, int *n_out, uint64_t *seed)
{
	char **lines = NULL;
	int n = 0, cap = 0;
	char buf[MAX_LINE];

	*seed = 1;
	while (fgets(buf, sizeof(buf), in)) {
		char *p = strchr(buf, '\n');
		char *s;

		if (p)
			*p = 0;
		if (!buf[0])
			continue;
		if (buf[0] == '#') {
			*seed = dt_trace_seed(buf);
			continue;
		}
		s = strdup(buf);
		if (!s)
			break;
		if (n == cap) {
			cap = cap ? cap * 2 : 64;
			lines = realloc(lines, (size_t)cap * sizeof(*lines));
			if (!lines)
				break;
		}
		lines[n++] = s;
	}
	*n_out = n;
	return lines;
}

int main(int argc, char **argv)
{
	enum kind kind = K_PIPE;
	const char *aname = "linux", *other_path = NULL, *log_path = NULL;
	char **lines;
	FILE *out = stdout, *other = NULL, *log = NULL;
	uint64_t seed;
	int n, i, rc = 0;

	signal(SIGPIPE, SIG_IGN);
	for (i = 1; i < argc; i++) {
		if (!strcmp(argv[i], "--kind") && i + 1 < argc) {
			i++;
			if (!strcmp(argv[i], "pipe"))
				kind = K_PIPE;
			else if (!strcmp(argv[i], "eventfd"))
				kind = K_EVENTFD;
			else if (!strcmp(argv[i], "block"))
				kind = K_BLOCK;
			else if (!strcmp(argv[i], "char"))
				kind = K_CHAR;
			else if (!strcmp(argv[i], "net"))
				kind = K_NET;
			else {
				fprintf(stderr, "unknown kind '%s'\n", argv[i]);
				return 1;
			}
		} else if (!strcmp(argv[i], "--adapter") && i + 1 < argc) {
			aname = argv[++i];
		} else if (!strcmp(argv[i], "--compare-other") && i + 1 < argc) {
			other_path = argv[++i];
		} else if (!strcmp(argv[i], "--log") && i + 1 < argc) {
			log_path = argv[++i];
		} else {
			fprintf(stderr, "usage: %s --kind KIND --adapter NAME "
				"[--compare-other LOG] [--log FILE] < trace\n",
				argv[0]);
			return 1;
		}
	}

	lines = load_trace(stdin, &n, &seed);

	if (log_path) {
		log = fopen(log_path, "w");
		if (!log) {
			perror(log_path);
			return 1;
		}
	}
	if (other_path) {
		other = fopen(other_path, "r");
		out = tmpfile();
		if (!other || !out) {
			perror(other_path);
			return 1;
		}
	}

	switch (kind) {
	case K_PIPE: {
		const struct pipe_adapter *a = pipe_adapter(aname);

		if (!a)
			return 1;
		run_pipe(a, lines, n, seed, out);
		break;
	}
	case K_EVENTFD: {
		const struct eventfd_adapter *a = eventfd_adapter(aname);

		if (!a)
			return 1;
		run_eventfd(a, lines, n, seed, out);
		break;
	}
	case K_BLOCK: {
		const struct block_adapter *a = block_adapter(aname);

		if (!a)
			return 1;
		run_block(a, lines, n, seed, out);
		break;
	}
	case K_CHAR: {
		const struct char_adapter *a = char_adapter(aname);

		if (!a)
			return 1;
		run_char(a, lines, n, seed, out);
		break;
	}
	case K_NET: {
		const struct net_adapter *a = net_adapter(aname);

		if (!a)
			return 1;
		run_net(a, lines, n, seed, out);
		break;
	}
	}
	if (log) {
		rewind(out);
		{
			char line[512];

			while (fgets(line, sizeof(line), out))
				fputs(line, log);
		}
		fclose(log);
	}
	if (other) {
		rewind(out);
		rc = dt_first_divergence(out, other);
	}
	if (fflush(out) == EOF)
		rc = 1;
	return rc;
}
