// SPDX-License-Identifier: MIT
#include <stdint.h>
#include <stdio.h>

struct __kfifo {
	uint32_t in;
	uint32_t out;
	uint32_t mask;
	uint32_t esize;
	void *data;
};

extern uint32_t __kfifo_out_linear(struct __kfifo *fifo,
					 uint32_t *tail, uint32_t n);

/* The unchanged Kbuild IR emits a jump to this kernel return thunk. */
__attribute__((naked)) void __x86_return_thunk(void)
{
	__asm__ volatile("ret");
}

int main(void)
{
	struct __kfifo fifo = { .in = 6, .out = 2, .mask = 7, .esize = 1 };
	uint32_t tail = 0, short_read, long_read;

	short_read = __kfifo_out_linear(&fifo, &tail, 2);
	short_read = (short_read << 16) | tail;
	tail = 0;
	long_read = __kfifo_out_linear(&fifo, &tail, 10);
	long_read = (long_read << 16) | tail;
	printf("KFIFO_NATIVE_RESULT short=%u long=%u\n",
		short_read, long_read);
	return short_read != 0x00020002 || long_read != 0x00040002;
}
