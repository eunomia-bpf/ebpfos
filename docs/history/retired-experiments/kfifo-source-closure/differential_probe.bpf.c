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

struct request {
	u32 in;
	u32 out;
	u32 mask;
	u32 n;
};

static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *)1;
extern u32 __kfifo_out_linear(struct __kfifo *fifo, u32 *tail, u32 n);

SEC("syscall/kfifo_differential")
int kfifo_differential(struct request *request)
{
	u32 key = 0, tail = 0, count;
	struct __kfifo *fifo = bpf_map_lookup_elem(&state, &key);

	if (!fifo)
		return -1;
	fifo->in = request->in;
	fifo->out = request->out;
	fifo->mask = request->mask;
	fifo->esize = 1;
	count = __kfifo_out_linear(fifo, &tail, request->n);
	return (int)((count << 16) | tail);
}

char LICENSE[] SEC("license") = "GPL";
