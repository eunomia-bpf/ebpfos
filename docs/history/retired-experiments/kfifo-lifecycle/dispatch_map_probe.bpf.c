// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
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

struct buffers {
	unsigned char data[MAX_CAPACITY];
	unsigned char source[MAX_CAPACITY];
	unsigned char dest[MAX_CAPACITY];
};

struct {
	__uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
	__uint(max_entries, 1);
	__uint(key_size, sizeof(u32));
	__uint(value_size, sizeof(struct buffers));
} state SEC(".maps");

static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *)1;

extern int __kfifo_init(struct __kfifo *fifo, void *buffer,
			unsigned int size, unsigned long esize);
extern u32 __kfifo_in(struct __kfifo *fifo, const void *buf, u32 len);
extern u32 __kfifo_out(struct __kfifo *fifo, void *buf, u32 len);

#ifdef SHARED_RUN_CAPACITY
#define CAPACITY_ATTR __attribute__((noinline))
#else
#define CAPACITY_ATTR __attribute__((always_inline))
#endif
static CAPACITY_ATTR int run_capacity(struct request *request,
						      u32 capacity,
						      struct buffers *buffers)
{
	struct __kfifo fifo = {};
	u32 n = request->n, put, got, sum = 0;

	if (n > 2 * MAX_CAPACITY)
		return -1;
	__builtin_memset(buffers, 0, sizeof(*buffers));
	if (__kfifo_init(&fifo, buffers->data, capacity, 1))
		return -2;
#ifdef PRESERVE_LOOPS
#pragma clang loop unroll(disable)
#endif
	for (int i = 0; i < MAX_CAPACITY; i++)
		buffers->source[i] = (unsigned char)(i + 1 + request->base);
	put = __kfifo_in(&fifo, buffers->source, n);
	got = __kfifo_out(&fifo, buffers->dest, n);
	if (put != got || fifo.in != fifo.out)
		return -3;
#ifdef PRESERVE_LOOPS
#pragma clang loop unroll(disable)
#endif
	for (int i = 0; i < MAX_CAPACITY; i++) {
		if (buffers->dest[i] !=
		    (i < got ? buffers->source[i] : 0))
			return -4;
		sum += buffers->dest[i];
	}
	return (int)((put << 16) | (fifo.mask << 8) | sum);
}

SEC("syscall/kfifo_lifecycle")
int kfifo_lifecycle(struct request *request)
{
	u32 key = 0;
	u32 size = request->size;
	struct buffers *buffers;

	if (size < 2 || size > MAX_CAPACITY)
		return -1;
	buffers = bpf_map_lookup_elem(&state, &key);
	if (!buffers)
		return -5;
	if (size < 4)
		return run_capacity(request, 2, buffers);
	if (size < 8)
		return run_capacity(request, 4, buffers);
	if (size < 16)
		return run_capacity(request, 8, buffers);
#if MAX_CAPACITY >= 32
	if (size < 32)
		return run_capacity(request, 16, buffers);
#endif
#if MAX_CAPACITY >= 64
	if (size < 64)
		return run_capacity(request, 32, buffers);
#endif
#if MAX_CAPACITY >= 128
	if (size < 128)
		return run_capacity(request, 64, buffers);
#endif
#if MAX_CAPACITY >= 256
	if (size < 256)
		return run_capacity(request, 128, buffers);
#endif
	return run_capacity(request, MAX_CAPACITY, buffers);
}

char LICENSE[] SEC("license") = "GPL";
