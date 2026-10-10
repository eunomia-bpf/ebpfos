// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
typedef unsigned int u32;

struct __kfifo {
	u32 in, out, mask, esize;
	void *data;
};
struct request {
	u32 size, n, base, op;
};
struct state_value {
	u32 in, out, mask, esize;
	unsigned char data[16], source[16], dest[16];
};
struct {
	__uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
	__uint(max_entries, 1);
	__uint(key_size, sizeof(u32));
	__uint(value_size, sizeof(struct state_value));
} state SEC(".maps");
static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *)1;

extern int __kfifo_init(struct __kfifo *fifo, void *buffer,
			unsigned int size, unsigned long esize);
extern u32 __kfifo_in(struct __kfifo *fifo, const void *buf, u32 len);
extern u32 __kfifo_out(struct __kfifo *fifo, void *buf, u32 len);

SEC("syscall/kfifo_init")
int kfifo_init_entry(struct request *request)
{
	u32 key = 0;
	struct state_value *value = bpf_map_lookup_elem(&state, &key);
	struct __kfifo fifo;

	if (!value || request->size != 16)
		return -1;
	if (request->op == 3) {
		if (value->mask != 15 || value->esize != 1 ||
		    value->in != value->out)
			return -3;
		value->in = 0xffffffffU;
		value->out = 0xffffffffU;
		return 0;
	}
	if (request->op != 0)
		return -4;
	__builtin_memset(value, 0, sizeof(*value));
	if (__kfifo_init(&fifo, value->data, 16, 1))
		return -2;
	value->mask = fifo.mask;
	value->esize = fifo.esize;
	return fifo.mask;
}

SEC("syscall/kfifo_in")
int kfifo_in_entry(struct request *request)
{
	u32 key = 0, count;
	struct state_value *value = bpf_map_lookup_elem(&state, &key);
	struct __kfifo fifo;

	if (!value || request->size != 16 || request->n != 1 ||
	    value->mask != 15 || value->esize != 1 ||
	    value->in - value->out > 16)
		return -1;
	fifo.in = value->in;
	fifo.out = value->out;
	fifo.mask = value->mask;
	fifo.esize = value->esize;
	fifo.data = value->data;
	value->source[0] = (unsigned char)request->base;
	count = __kfifo_in(&fifo, value->source, 1);
	value->in = fifo.in;
	value->out = fifo.out;
	return count;
}

SEC("syscall/kfifo_out")
int kfifo_out_entry(struct request *request)
{
	u32 key = 0, count;
	struct state_value *value = bpf_map_lookup_elem(&state, &key);
	struct __kfifo fifo;

	if (!value || request->size != 16 || request->n != 1 ||
	    value->mask != 15 || value->esize != 1 ||
	    value->in - value->out > 16)
		return -1;
	fifo.in = value->in;
	fifo.out = value->out;
	fifo.mask = value->mask;
	fifo.esize = value->esize;
	fifo.data = value->data;
	count = __kfifo_out(&fifo, value->dest, 1);
	if (count && value->dest[0] != value->source[0])
		return -4;
	value->in = fifo.in;
	value->out = fifo.out;
	return count;
}

char LICENSE[] SEC("license") = "GPL";
