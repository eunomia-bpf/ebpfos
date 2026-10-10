// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;
#ifndef MAX_CAPACITY
#define MAX_CAPACITY 16
#endif

struct __kfifo {
	u32 in, out, mask, esize;
	void *data;
};

struct request {
	u32 size, n, base;
};

extern int __kfifo_init(struct __kfifo *fifo, void *buffer,
			unsigned int size, unsigned long esize);
extern u32 __kfifo_in(struct __kfifo *fifo, const void *buf, u32 len);
extern u32 __kfifo_out(struct __kfifo *fifo, void *buf, u32 len);

static __attribute__((always_inline)) int run_capacity(struct request *request,
						      u32 capacity)
{
	unsigned char data[MAX_CAPACITY] = {};
	unsigned char source[MAX_CAPACITY], dest[MAX_CAPACITY] = {};
	struct __kfifo fifo = {};
	u32 n = request->n, put, got, sum = 0;

	if (n > 2 * MAX_CAPACITY)
		return -1;
	if (__kfifo_init(&fifo, data, capacity, 1))
		return -2;
	for (int i = 0; i < MAX_CAPACITY; i++)
		source[i] = (unsigned char)(i + 1 + request->base);
	put = __kfifo_in(&fifo, source, n);
	got = __kfifo_out(&fifo, dest, n);
	if (put != got || fifo.in != fifo.out)
		return -3;
	for (int i = 0; i < MAX_CAPACITY; i++) {
		if (dest[i] != (i < got ? source[i] : 0))
			return -4;
		sum += dest[i];
	}
	return (int)((put << 16) | (fifo.mask << 8) | sum);
}

SEC("syscall/kfifo_lifecycle")
int kfifo_lifecycle(struct request *request)
{
	u32 size = request->size;

	if (size < 2 || size > MAX_CAPACITY)
		return -1;
	if (size < 4)
		return run_capacity(request, 2);
	if (size < 8)
		return run_capacity(request, 4);
	if (size < 16)
		return run_capacity(request, 8);
#if MAX_CAPACITY >= 32
	if (size < 32)
		return run_capacity(request, 16);
#endif
#if MAX_CAPACITY >= 64
	if (size < 64)
		return run_capacity(request, 32);
#endif
#if MAX_CAPACITY >= 128
	if (size < 128)
		return run_capacity(request, 64);
#endif
#if MAX_CAPACITY >= 256
	if (size < 256)
		return run_capacity(request, 128);
#endif
	return run_capacity(request, MAX_CAPACITY);
}

char LICENSE[] SEC("license") = "GPL";
