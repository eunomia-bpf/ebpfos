// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;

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

SEC("syscall/kfifo_lifecycle")
int kfifo_lifecycle(struct request *request)
{
	unsigned char data[16] = {};
	unsigned char source[16], dest[16] = {};
	struct __kfifo fifo = {};
	u32 n = request->n, put, got, sum = 0;
#ifdef FIXED_SIZE
	u32 size = FIXED_SIZE;
#else
	u32 size = request->size;
#endif

	if (size < 2 || size > 16 || n > 32)
		return -1;
	if (__kfifo_init(&fifo, data, size, 1))
		return -2;
	for (int i = 0; i < 16; i++)
		source[i] = (unsigned char)(i + 1 + request->base);
	put = __kfifo_in(&fifo, source, n);
	got = __kfifo_out(&fifo, dest, n);
	if (put != got || fifo.in != fifo.out)
		return -3;
	for (int i = 0; i < 16; i++) {
		if (dest[i] != (i < got ? source[i] : 0))
			return -4;
		sum += dest[i];
	}
	return (int)((put << 16) | (fifo.mask << 8) | sum);
}

char LICENSE[] SEC("license") = "GPL";
