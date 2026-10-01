/* tools/difftest/trace.c - seeded deterministic pipe-operation trace.
 * SPDX-License-Identifier: MIT
 *
 * Usage: difftest-trace [seed] [nops] > trace.txt
 *
 * One operation per line:
 *   W <len>        blocking write of len bytes
 *   R <len> [nb]   read of up to len bytes; `nb` = O_NONBLOCK
 *   P              poll readiness of both ends
 *   CR             close the read end
 *   CW             close the write end
 *
 * The trace is built so that no blocking operation can ever wait: a blocking
 * write is only emitted when len fits the modeled free space (<= 8192, well
 * under the 64 KiB default pipe capacity) or when the read end is closed
 * (EPIPE, immediate); a blocking read is only emitted when len bytes are
 * already available or the write end is closed (partial read / EOF). */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static uint64_t rng_state;
static uint64_t rnd(void)
{
	rng_state = rng_state * 6364136223846793005ULL + 1442695040888963407ULL;
	return rng_state >> 17;
}

static const unsigned wlen_tab[] = { 1, 17, 100, 1024, 3000, 4096, 5000, 8192 };
static const unsigned rlen_tab[] = { 1, 100, 512, 1024, 4096, 8192 };
#define NTAB(t) (sizeof(t) / sizeof((t)[0]))

/* Returns 1 if a line was emitted. */
static unsigned emit_write(unsigned *unread, int ropen, int wopen)
{
	unsigned len;

	if (!wopen) {			/* write on a closed fd -> EBADF */
		printf("W 100\n");
		return 1;
	}
	len = wlen_tab[rnd() % NTAB(wlen_tab)];
	if (ropen && *unread + len > 8192)	/* would block; retry small */
		len = 1 + (unsigned)(rnd() % 100);
	if (ropen && *unread + len > 8192)
		return 0;			/* still full; caller emits P */
	printf("W %u\n", len);
	if (ropen)
		*unread += len;			/* reader open: bytes are buffered */
	else
		*unread = 0;			/* EPIPE: nothing buffered */
	return 1;
}

static unsigned emit_read(unsigned *unread, int ropen, int wopen)
{
	unsigned len = rlen_tab[rnd() % NTAB(rlen_tab)];
	unsigned got;
	int nb = (int)(rnd() % 2);

	if (!ropen) {				/* read on a closed fd -> EBADF */
		printf("R %u%s\n", len, nb ? " nb" : "");
		return 1;
	}
	if (!nb && wopen && *unread < len)
		nb = 1;				/* blocking read would wait */
	printf("R %u%s\n", len, nb ? " nb" : "");
	got = *unread < len ? *unread : len;
	*unread -= got;
	return 1;
}

int main(int argc, char **argv)
{
	uint64_t seed = argc > 1 ? strtoull(argv[1], NULL, 0) : 1;
	unsigned nops = argc > 2 ? (unsigned)strtoul(argv[2], NULL, 0) : 300;
	unsigned unread = 0, i;
	unsigned cr_at = nops * 88 / 100, cw_at = nops * 95 / 100;
	int ropen = 1, wopen = 1;

	rng_state = seed;
	printf("# difftest trace v1 seed=%llu ops=%u\n",
	       (unsigned long long)seed, nops);
	for (i = 0; i < nops; i++) {
		unsigned r = (unsigned)(rnd() % 100);

		/* Close events are scheduled late so the middle of the trace
		 * exercises live-pipe semantics (EAGAIN, partial reads,
		 * partial writes), and both ends stay open long enough for
		 * EPIPE and EBADF to be reachable at the end. */
		if (i == cr_at) {
			printf("CR\n");
			ropen = 0;
			continue;
		}
		if (i == cw_at) {
			printf("CW\n");
			wopen = 0;
			continue;
		}
		if (ropen && wopen && unread > 4096) {
			/* Pin writes block when the buffer is full; drain it
			 * with a nonblocking read first. */
			unsigned len = rlen_tab[rnd() % NTAB(rlen_tab)] | 1;
			printf("R %u nb\n", len);
			unread -= unread < len ? unread : len;
		} else if (r < 40) {
			if (!emit_write(&unread, ropen, wopen))
				printf("P\n");
		} else if (r < 70) {
			emit_read(&unread, ropen, wopen);
		} else if (r < 82) {
			printf("P\n");
		} else if (!ropen && wopen) {
			/* Write with the read end gone: EPIPE (SIGPIPE must
			 * be ignored by the harness). */
			printf("W 100\n");
			unread = 0;
		} else if (ropen && wopen) {
			/* Fill towards capacity so the next blocking write or
			 * the drain branch above has work to do. */
			printf("W 4096\n");
			unread += 4096;
		} else {
			printf("P\n");
		}
	}
	return 0;
}
