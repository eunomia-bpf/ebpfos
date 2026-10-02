// SPDX-License-Identifier: MIT
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

struct __kfifo {
	uint32_t in, out, mask, esize;
	void *data;
};

extern int __kfifo_init(struct __kfifo *fifo, void *buffer,
			unsigned int size, size_t esize);
extern int __kfifo_init_ctlz(struct __kfifo *fifo, void *buffer,
			     unsigned int size, size_t esize);

/* The unchanged x86 Kbuild IR branches to this kernel return thunk. */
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
	uint32_t seed = 0x62737231;
	static uint8_t buffer[8192];

	for (uint32_t i = 0; i < 512; i++) {
		uint32_t esize = 1u << (i % 4);
		uint32_t units = 1 + next_random(&seed) % 1024;
		struct __kfifo original = {}, ctlz = {};
		int a, b;

		if (i % 17 == 0)
			units = 1;
		if (i % 17 == 1)
			units = 1u << ((i % 10) + 1);
		a = __kfifo_init(&original, buffer, units * esize, esize);
		b = __kfifo_init_ctlz(&ctlz, buffer, units * esize, esize);
		if (a != b || original.in != ctlz.in ||
		    original.out != ctlz.out || original.mask != ctlz.mask ||
		    original.esize != ctlz.esize || original.data != ctlz.data) {
			printf("KFIFO_BSR_DIFF_FAIL case=%u units=%u esize=%u original=%d ctlz=%d masks=%u/%u\n",
				i, units, esize, a, b, original.mask, ctlz.mask);
			return 1;
		}
	}
	puts("KFIFO_BSR_NATIVE_DIFF_PASS cases=512 seed=0x62737231");
	return 0;
}
