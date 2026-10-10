// SPDX-License-Identifier: MIT
#include <stdint.h>
#include <stdio.h>
#include <string.h>

struct __kfifo {
	uint32_t in, out, mask, esize;
	void *data;
};

extern uint32_t __kfifo_in(struct __kfifo *fifo, const void *buf, uint32_t len);
extern uint32_t __kfifo_in_expanded(struct __kfifo *fifo, const void *buf,
					   uint32_t len);
extern uint32_t __kfifo_out(struct __kfifo *fifo, void *buf, uint32_t len);
extern uint32_t __kfifo_out_expanded(struct __kfifo *fifo, void *buf,
					    uint32_t len);

/* Kbuild's x86 IR branches to this kernel return thunk. */
__attribute__((naked)) void __x86_return_thunk(void)
{
	__asm__ volatile("ret");
}

static uint32_t next_random(uint32_t *state)
{
	uint32_t x = *state;

	x ^= x << 13;
	x ^= x >> 17;
	x ^= x << 5;
	return *state = x;
}

int main(void)
{
	uint32_t seed = 0x6d656d63;
	uint8_t data_a[1024], data_b[1024], source[2048];
	uint8_t out_a[2048], out_b[2048];

	for (uint32_t i = 0; i < 512; i++) {
		uint32_t size = 1u << ((i % 10) + 1);
		uint32_t used = next_random(&seed) % (size + 1);
		uint32_t out = i < 4 ? UINT32_MAX - i : next_random(&seed);
		uint32_t len = next_random(&seed) % (2 * size + 1);
		uint32_t a, b;
		struct __kfifo fifo_a = {
			.in = out + used, .out = out,
			.mask = size - 1, .esize = 1, .data = data_a,
		};
		struct __kfifo fifo_b = {
			.in = out + used, .out = out,
			.mask = size - 1, .esize = 1, .data = data_b,
		};

		if (i % 16 == 0)
			fifo_a.in = fifo_b.in = out;
		if (i % 16 == 1)
			fifo_a.in = fifo_b.in = out + size;
		if (i % 16 == 2)
			len = 0;
		if (i % 16 == 3)
			len = 2 * size;
		for (uint32_t j = 0; j < size; j++)
			data_a[j] = data_b[j] = (uint8_t)next_random(&seed);
		for (uint32_t j = 0; j < sizeof(source); j++)
			source[j] = (uint8_t)next_random(&seed);

		a = __kfifo_in(&fifo_a, source, len);
		b = __kfifo_in_expanded(&fifo_b, source, len);
		if (a != b || fifo_a.in != fifo_b.in ||
		    fifo_a.out != fifo_b.out ||
		    memcmp(data_a, data_b, size)) {
			printf("KFIFO_MEMCPY_DIFF_FAIL method=in case=%u original=%u expanded=%u\n",
			       i, a, b);
			return 1;
		}

		fifo_a.in = fifo_b.in = out + used;
		fifo_a.out = fifo_b.out = out;
		memcpy(data_b, data_a, size);
		memset(out_a, 0xa5, sizeof(out_a));
		memset(out_b, 0xa5, sizeof(out_b));
		a = __kfifo_out(&fifo_a, out_a, len);
		b = __kfifo_out_expanded(&fifo_b, out_b, len);
		if (a != b || fifo_a.in != fifo_b.in ||
		    fifo_a.out != fifo_b.out ||
		    memcmp(out_a, out_b, sizeof(out_a)) ||
		    memcmp(data_a, data_b, size)) {
			printf("KFIFO_MEMCPY_DIFF_FAIL method=out case=%u original=%u expanded=%u\n",
			       i, a, b);
			return 1;
		}
	}
	puts("KFIFO_MEMCPY_NATIVE_DIFF_PASS cases=512 methods=2 seed=0x6d656d63");
	return 0;
}
