// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
typedef unsigned int u32;

struct __kfifo {
	u32 in;
	u32 out;
	u32 mask;
	u32 esize;
	void *data;
};

struct {
	__uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
	__uint(max_entries, 1);
	__uint(key_size, sizeof(u32));
	__uint(value_size, sizeof(struct __kfifo));
} state SEC(".maps");

static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *)1;
extern u32 __kfifo_out_linear(struct __kfifo *fifo, u32 *tail, u32 n);

struct request {
	u32 method;
	u32 n;
};

SEC("syscall/kfifo_linear_probe")
int kfifo_linear_probe(struct request *request)
{
	u32 key = 0, tail = 0, count;
	struct __kfifo *fifo = bpf_map_lookup_elem(&state, &key);

	if (!fifo)
		return 0x7fff;
	if (request->method == 1) {
		fifo->in = 6;
		fifo->out = 2;
		fifo->mask = 7;
		fifo->esize = 1;
		return 0;
	}
	if (request->method == 2) {
		count = __kfifo_out_linear(fifo, &tail, request->n);
		return (int)((count << 16) | tail);
	}
	return 0x7ffe;
}

char LICENSE[] SEC("license") = "GPL";
