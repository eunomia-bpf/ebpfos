// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
typedef unsigned int u32;

struct __kfifo {
	u32 in, out, mask, esize;
	void *data;
};

struct state_value {
	u32 in, out;
	unsigned char data[16];
	unsigned char observed[16];
};

struct {
	__uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
	__uint(max_entries, 1);
	__uint(key_size, sizeof(u32));
	__uint(value_size, sizeof(struct state_value));
} state SEC(".maps");

struct request {
	u32 op, n, base;
};

static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *)1;
extern u32 __kfifo_in(struct __kfifo *fifo, const void *buf, u32 len);
extern u32 __kfifo_out(struct __kfifo *fifo, void *buf, u32 len);

SEC("syscall/kfifo_persistent")
int kfifo_persistent(struct request *request)
{
	u32 key = 0, n = request->n, count;
	struct state_value *value = bpf_map_lookup_elem(&state, &key);
	unsigned char source[16];

	if (!value)
		return -3;
	if (request->op == 1) {
		value->in = n;
		value->out = n;
		for (int i = 0; i < 16; i++) {
			value->data[i] = 0;
			value->observed[i] = 0;
		}
		return 0;
	}
	if (n > 16)
		return -1;
	if (value->in - value->out > 16)
		return -4;
	struct __kfifo fifo = {
		.in = value->in, .out = value->out,
		.mask = 15, .esize = 1, .data = value->data,
	};
	if (request->op == 2) {
		for (int i = 0; i < 16; i++)
			source[i] = (unsigned char)(i + 1 + request->base);
		count = __kfifo_in(&fifo, source, n);
	} else if (request->op == 3) {
		__builtin_memset(value->observed, 0, 16);
		count = __kfifo_out(&fifo, value->observed, n);
	} else {
		return -2;
	}
	value->in = fifo.in;
	value->out = fifo.out;
	return (int)count;
}

char LICENSE[] SEC("license") = "GPL";
