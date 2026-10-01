/* tools/difftest/common.c - shared payload, CRC, logging, comparison.
 * SPDX-License-Identifier: MIT */
#include <string.h>

#include "common.h"

#include <stdlib.h>

static int crc_ready;
static uint32_t crc_tab[256];

uint32_t dt_crc32(const void *p, size_t n)
{
	const unsigned char *b = p;
	uint32_t c = 0xFFFFFFFFu;
	size_t i;

	if (!crc_ready) {
		uint32_t i2, j, v;

		for (i2 = 0; i2 < 256; i2++) {
			v = i2;
			for (j = 0; j < 8; j++)
				v = (v >> 1) ^ (0xEDB88320u & (0u - (v & 1u)));
			crc_tab[i2] = v;
		}
		crc_ready = 1;
	}
	for (i = 0; i < n; i++)
		c = (c >> 8) ^ crc_tab[(c ^ b[i]) & 0xFF];
	return c ^ 0xFFFFFFFFu;
}

static uint64_t splitmix64(uint64_t *s)
{
	uint64_t z = (*s += 0x9E3779B97F4A7C15ULL);

	z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
	z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
	return z ^ (z >> 31);
}

void dt_payload(uint64_t seed, unsigned op, void *buf, size_t len)
{
	unsigned char *b = buf;
	uint64_t s = seed ^ (0x100000001B3ULL * ((uint64_t)op + 1));
	size_t i;

	for (i = 0; i < len; i += 8) {
		uint64_t v = splitmix64(&s);
		size_t n = len - i < 8 ? len - i : 8;

		memcpy(b + i, &v, n);
	}
}

uint64_t dt_trace_seed(const char *line)
{
	const char *p = strstr(line, "seed=");

	return p ? strtoull(p + 5, NULL, 0) : 0;
}

void dt_log_bytes(FILE *out, unsigned idx, const unsigned char *p, size_t n)
{
	size_t off;

	for (off = 0; off < n; off += DT_HEX_CHUNK) {
		size_t k = n - off < DT_HEX_CHUNK ? n - off : DT_HEX_CHUNK;
		size_t i;

		fprintf(out, "D%u ", idx);
		for (i = 0; i < k; i++)
			fprintf(out, "%02x", p[off + i]);
		fputc('\n', out);
	}
}

int dt_first_divergence(FILE *a, FILE *b)
{
	char la[256], lb[256];
	unsigned lineno = 0;

	while (1) {
		char *x = fgets(la, sizeof(la), a);
		char *y = fgets(lb, sizeof(lb), b);

		if (!x && !y)
			return 0;
		lineno++;
		if (!x || !y || strcmp(la, lb)) {
			printf("DIVERGENCE line %u\n", lineno);
			printf("  lhs: %s", x ? la : "<eof>\n");
			printf("  rhs: %s", y ? lb : "<eof>\n");
			return 1;
		}
	}
}
