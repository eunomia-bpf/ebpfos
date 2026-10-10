// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;

struct __kfifo {
	u32 in, out, mask, esize;
	void *data;
};

struct request {
	u32 size;
};

extern int __kfifo_init(struct __kfifo *fifo, void *buffer,
			unsigned int size, unsigned long esize);

SEC("syscall/kfifo_init_probe")
int kfifo_init_probe(struct request *request)
{
	unsigned char buffer[64] = {};
	struct __kfifo fifo = {};
	u32 size = request->size;
	int rc;

	if (size < 1 || size > 64)
		return -1;
	rc = __kfifo_init(&fifo, buffer, size, 1);
	if (fifo.in || fifo.out || fifo.esize != 1 || fifo.data != buffer)
		return -2;
	if (size == 1)
		return rc == -22 && fifo.mask == 0 ? 0 : -3;
	if (rc)
		return -4;
	return (int)fifo.mask;
}

char LICENSE[] SEC("license") = "GPL";
