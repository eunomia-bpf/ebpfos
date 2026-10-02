/* tools/difftest/trace.c - seeded deterministic operation traces.
 * SPDX-License-Identifier: MIT
 *
 * Usage: difftest-trace [kind] [seed] [nops] > trace.txt
 *
 * kind: pipe (default) | eventfd | block | char.  The header line is
 * `# difftest <kind> trace v1 seed=<seed> ops=<nops>`; replay reads the seed
 * back from it to regenerate identical payloads.
 *
 * pipe ops:    W <len> | R <len> [nb] | P | CR | CW
 * eventfd ops: O <sem> | W <value> [nb] | R [nb] | P | X
 *   <value> is the 64-bit little-endian value the operation writes; the
 *   trace carries it explicitly so the trace documents the exercise of the
 *   64-bit wrap-around.
 * block ops:   W <off> <len> | R <off> <len> | F | X
 *   offsets are 512-byte aligned within the modeled device.
 * char ops:    O <dev> <flags> | W <flags> <len> [nb] | R <flags> <len> [nb]
 *              V/U <flags> <l1> <l2> (readv/writev) | S <off> <whence>
 *   <dev> selects null/zero/full and <flags> the open mode.
 * net ops:     O <if> | IF <if> | AM <aa:bb:cc:dd:ee:ff> | GM | SC <on> | GC
 *              SU <on> | SP <on> | GF | GI | TX <len> <nframes> | ST
 *   `O`/`IF` select the interface (dummy0 or a private veth pair); the first
 *   driving op implicitly starts the device. Every net line echoes the
 *   resulting observable, so the first field that differs is the divergence.
 * Trace semantics (see README): no operation may block. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "char_adapter.h"
#include "net_adapter.h"

static uint64_t rng_state;

static uint64_t rnd(void)
{
	rng_state = rng_state * 6364136223846793005ULL + 1442695040888963407ULL;
	return rng_state >> 17;
}

/* ---- pipe (lane C, phase 1) -------------------------------------------- */

static const unsigned wlen_tab[] = { 1, 17, 100, 1024, 3000, 4096, 5000, 8192 };
static const unsigned rlen_tab[] = { 1, 100, 512, 1024, 4096, 8192 };
#define NTAB(t) (sizeof(t) / sizeof((t)[0]))

static unsigned emit_write(unsigned *unread, int ropen, int wopen)
{
	unsigned len;

	if (!wopen) {
		printf("W 100\n");
		return 1;
	}
	len = wlen_tab[rnd() % NTAB(wlen_tab)];
	if (ropen && *unread + len > 8192)
		len = 1 + (unsigned)(rnd() % 100);
	if (ropen && *unread + len > 8192)
		return 0;
	printf("W %u\n", len);
	if (ropen)
		*unread += len;
	else
		*unread = 0;
	return 1;
}

static void emit_pipe_read(unsigned *unread, int ropen, int wopen)
{
	unsigned len = rlen_tab[rnd() % NTAB(rlen_tab)];
	unsigned got;
	int nb = (int)(rnd() % 2);

	if (!ropen) {
		printf("R %u%s\n", len, nb ? " nb" : "");
		return;
	}
	if (!nb && wopen && *unread < len)
		nb = 1;
	printf("R %u%s\n", len, nb ? " nb" : "");
	got = *unread < len ? *unread : len;
	*unread -= got;
}

static void gen_pipe(unsigned nops, uint64_t seed)
{
	unsigned unread = 0, i;
	unsigned cr_at = nops * 88 / 100, cw_at = nops * 95 / 100;
	int ropen = 1, wopen = 1;

	rng_state = seed;
	printf("# difftest pipe trace v1 seed=%llu ops=%u\n",
	       (unsigned long long)seed, nops);
	for (i = 0; i < nops; i++) {
		unsigned r = (unsigned)(rnd() % 100);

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
			unsigned len = rlen_tab[rnd() % NTAB(rlen_tab)] | 1;

			printf("R %u nb\n", len);
			unread -= unread < len ? unread : len;
		} else if (r < 40) {
			if (!emit_write(&unread, ropen, wopen))
				printf("P\n");
		} else if (r < 70) {
			emit_pipe_read(&unread, ropen, wopen);
		} else if (r < 82) {
			printf("P\n");
		} else if (!ropen && wopen) {
			printf("W 100\n");
			unread = 0;
		} else if (ropen && wopen) {
			printf("W 4096\n");
			unread += 4096;
		} else {
			printf("P\n");
		}
	}
}

/* ---- eventfd ----------------------------------------------------------- */

static const unsigned long long ef_val_tab[] = {
	0, 1, 2, 0xfffffffffffffffeULL, 0xffffffffffffffffULL,
	0x8000000000000000ULL, 12345, 0x0000000100000000ULL
};

static void gen_eventfd(unsigned nops, uint64_t seed)
{
	unsigned long long cnt = 0;	/* modeled 64-bit counter */
	int sem = 1;			/* exercise EFD_SEMAPHORE reads */
	unsigned i;

	rng_state = seed;
	printf("# difftest eventfd trace v1 seed=%llu ops=%u\n",
	       (unsigned long long)seed, nops);
	for (i = 0; i < nops; i++) {
		unsigned r = (unsigned)(rnd() % 100);

		if (i == 0) {
			printf("O 1\n");
			continue;
		}
		/* Writes: a nonblocking write succeeds with the full 64-bit
		 * value unless the counter is UINT64_MAX (EAGAIN); a
		 * blocking write wraps. Reads: semaphore mode consumes 1
		 * (EAGAIN when empty), value mode drains the whole counter.
		 * Blocking reads happen only when data is present. */
		if (r < 40) {
			unsigned long long v =
				ef_val_tab[rnd() % NTAB(ef_val_tab)];

			/* All eventfd writes carry O_NONBLOCK: a blocking
			 * write of a large value waits until the counter can
			 * absorb it, and a blocking read waits until data. */
			printf("W %llu nb\n", v);
			if (cnt == ~0ULL)
				continue;	/* EAGAIN */
			cnt += v;		/* 64-bit wrap */
		} else if (r < 70) {
			/* Reads are always O_NONBLOCK, for the same reason:
			 * once the two sides' counters diverge a blocking
			 * read can wait forever on an empty eventfd. */
			printf("R nb\n");
			if (cnt == 0)
				continue;	/* EAGAIN */
			cnt = sem ? cnt - 1 : 0;
		} else if (r < 90) {
			printf("P\n");
		} else {
			printf("W 1 nb\n");	/* nonblocking add */
			if (cnt != ~0ULL)
				cnt += 1;
		}
	}
}

/* ---- block device ------------------------------------------------------ */

#define BLK_TAIL (4L * 1024 * 1024)	/* modeled window inside the 32 MiB brd */
#define BLK_SEC  512L

static const unsigned blk_len_tab[] = { 512, 1024, 4096, 8192, 16384 };

static void gen_block(unsigned nops, uint64_t seed)
{
	unsigned i;

	rng_state = seed;
	printf("# difftest block trace v1 seed=%llu ops=%u size=%ld\n",
	       (unsigned long long)seed, nops, BLK_TAIL);
	for (i = 0; i < nops; i++) {
		unsigned r = (unsigned)(rnd() % 100);
		unsigned len = blk_len_tab[rnd() % NTAB(blk_len_tab)];
		long off = (long)(rnd() % (unsigned)((BLK_TAIL - 16384)
						     / BLK_SEC)) * BLK_SEC;

		if (r < 55) {
			printf("W %ld %u\n", off, len);
		} else if (r < 90) {
			printf("R %ld %u\n", off, len);
		} else if (r < 95) {
			printf("F\n");
		} else {
			printf("R %ld 512\n", (long)(rnd() % 8) * BLK_SEC);
		}
	}
}

/* ---- character devices (lane M3) --------------------------------------- */

static const unsigned ch_len_tab[] = { 1, 3, 64, 255, 4095, 4096, 4097, 16384 };

static void gen_char(unsigned nops, uint64_t seed)
{
	unsigned i;
	int dev = 0, flags = DT_FL_RDWR;

	rng_state = seed;
	printf("# difftest char trace v1 seed=%llu ops=%u\n",
	       (unsigned long long)seed, nops);
	printf("O %d %d\n", dev, flags);
	for (i = 0; i < nops; i++) {
		unsigned r = (unsigned)(rnd() % 100);
		unsigned len = ch_len_tab[rnd() % NTAB(ch_len_tab)];

		if (r < 6) {		/* reopen on another device/flag set */
			printf("X\n");
			dev = (int)(rnd() % 3);
			flags = (int)(rnd() % 3);
			printf("O %d %d\n", dev, flags);
		} else if (r < 36) {
			printf("W %d %u%s\n", flags, len, rnd() % 2 ? " nb" : "");
		} else if (r < 66) {
			printf("R %d %u%s\n", flags, len, rnd() % 2 ? " nb" : "");
		} else if (r < 78) {
			printf("V %d %u %u\n", flags, len, len > 1 ? len / 2 : 1);
		} else if (r < 90) {
			printf("U %d %u %u\n", flags, len, len > 1 ? len / 2 : 1);
		} else if (r < 97) {
			static const long offs[] = { 0, 1, 123, -1 };
			long off = offs[rnd() % NTAB(offs)];

			printf("S %ld %d\n", off, (int)(rnd() % 3));
		} else {
			printf("S 77 %d\n", (int)(rnd() % 3));
		}
	}
}

/* ---- network devices (lane network) ------------------------------------ */

/* Fixed address pool, all unicast. The current address is tracked so the
 * generated trace always re-reads the value it just wrote. */
static const unsigned char net_macs[][6] = {
	{ 0x02, 0x11, 0x22, 0x33, 0x44, 0x55 },
	{ 0x02, 0xaa, 0xbb, 0xcc, 0xdd, 0xee },
	{ 0x02, 0x01, 0x02, 0x03, 0x04, 0x05 },
	{ 0x02, 0xde, 0xad, 0xbe, 0xef, 0x01 },
};

static void gen_net(unsigned nops, uint64_t seed, int veth)
{
	static const unsigned len_tab[] = { 14, 42, 60, 100, 512, 1514 };
	unsigned i, mi = 0;

	rng_state = seed;
	printf("# difftest net trace v1 seed=%llu ops=%u\n",
	       (unsigned long long)seed, nops);
	if (veth)
		printf("IF %d\n", DT_NET_IF_VETH0);
	else
		printf("IF %d\n", DT_NET_IF_DUMMY0);
	printf("ISTART\n");
	if (veth) {
		/* get_iflink is veth-specific: it reports the peer index on every
		 * read, so it cannot drift. */
		printf("GI\n");
	}
	for (i = 0; i < nops; i++) {
		unsigned r = (unsigned)(rnd() % 100);

		if (r < 24) {
			mi = (mi + 1 + (unsigned)(rnd() % 3)) % 4;
			printf("AM %02x:%02x:%02x:%02x:%02x:%02x\n",
			       net_macs[mi][0], net_macs[mi][1],
			       net_macs[mi][2], net_macs[mi][3],
			       net_macs[mi][4], net_macs[mi][5]);
		} else if (r < 40) {
			printf("GM\n");
		} else if (r < 58) {
			unsigned len = len_tab[rnd() % NTAB(len_tab)];
			unsigned nf = 1 + (unsigned)(rnd() % 5);

			printf("TX %u %u\n", len, nf);
		} else if (r < 70) {
			printf("ST\n");
		} else if (r < 80) {
			printf("SC %u\n", (unsigned)(rnd() % 2));
		} else if (r < 88) {
			printf("GC\n");
		} else if (r < 94) {
			printf("SP %u\n", (unsigned)(rnd() % 2));
		} else if (r < 97) {
			/* Promiscuity needs the link up; cycle it explicitly. */
			printf("SU 0\n");
			printf("SU 1\n");
		} else {
			printf(veth ? "GI\n" : "GF\n");
		}
	}
}

int main(int argc, char **argv)
{
	const char *kind = argc > 1 ? argv[1] : "pipe";
	uint64_t seed = argc > 2 ? strtoull(argv[2], NULL, 0) : 1;
	unsigned nops = argc > 3 ? (unsigned)strtoul(argv[3], NULL, 0) : 300;

	if (!strcmp(kind, "pipe"))
		gen_pipe(nops, seed);
	else if (!strcmp(kind, "eventfd"))
		gen_eventfd(nops, seed);
	else if (!strcmp(kind, "block"))
		gen_block(nops, seed);
	else if (!strcmp(kind, "char"))
		gen_char(nops, seed);
	else if (!strcmp(kind, "net"))
		gen_net(nops, seed, 0);
	else if (!strcmp(kind, "veth"))
		gen_net(nops, seed, 1);
	else {
		fprintf(stderr, "unknown trace kind '%s'\n", kind);
		return 2;
	}
	return 0;
}
