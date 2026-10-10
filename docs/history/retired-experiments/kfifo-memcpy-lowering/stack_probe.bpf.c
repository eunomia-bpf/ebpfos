// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;

struct __kfifo {
	u32 in, out, mask, esize;
	void *data;
};

struct request {
	u32 n;
	u32 base;
};

extern u32 __kfifo_in(struct __kfifo *fifo, const void *buf, u32 len);

SEC("syscall/kfifo_memcpy_stack")
int kfifo_memcpy_stack(struct request *request)
{
	unsigned char data[16] = {};
	unsigned char source[16];
	struct __kfifo fifo = {
		.in = 0, .out = 0, .mask = 15,
		.esize = 1, .data = data,
	};
	u32 n = request->n;
	u32 count, sum = 0;

	if (n > 32)
		return -1;
	for (int i = 0; i < 16; i++)
		source[i] = (unsigned char)(i + 1 + request->base);
	count = __kfifo_in(&fifo, source, n);
	for (int i = 0; i < 16; i++)
		sum += data[i];
	return (int)((count << 16) | sum);
}

char LICENSE[] SEC("license") = "GPL";
