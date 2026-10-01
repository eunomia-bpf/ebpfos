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
extern u32 __kfifo_out(struct __kfifo *fifo, void *buf, u32 len);

SEC("syscall/kfifo_roundtrip")
int kfifo_roundtrip(struct request *request)
{
	unsigned char data[16] = {};
	unsigned char source[16], dest[16] = {};
	struct __kfifo fifo = {
		.in = 0, .out = 0, .mask = 15,
		.esize = 1, .data = data,
	};
	u32 n = request->n, put, got, sum = 0;

	if (n > 32)
		return -1;
	for (int i = 0; i < 16; i++)
		source[i] = (unsigned char)(i + 1 + request->base);
	put = __kfifo_in(&fifo, source, n);
	got = __kfifo_out(&fifo, dest, n);
	for (int i = 0; i < 16; i++) {
		if (dest[i] != (i < got ? source[i] : 0))
			return -3;
		sum += dest[i];
	}
	if (fifo.in != fifo.out)
		return -2;
	return (int)((put << 16) | (got << 8) | sum);
}

char LICENSE[] SEC("license") = "GPL";
