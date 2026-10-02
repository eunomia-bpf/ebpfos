// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
typedef unsigned int u32;

struct __kfifo {
	u32 in, out, mask, esize;
	void *data;
};
struct request {
	u32 size, esize, op, base;
};
struct state_value {
	u32 generation, consumed, produced, mask, esize;
	unsigned char data[32], source[32], dest[32];
};
#ifdef GENERATED_BINDING
#include "fifo_binding.h"
#endif
struct {
	__uint(type, 2);
	__uint(max_entries, 1);
	__uint(key_size, sizeof(u32));
	__uint(value_size, sizeof(struct state_value));
} state SEC(".maps");
static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *)1;

extern int __kfifo_init(struct __kfifo *fifo, void *buffer,
			unsigned int size, unsigned long esize);
extern u32 __kfifo_in(struct __kfifo *fifo, const void *buf, u32 len);
extern u32 __kfifo_out(struct __kfifo *fifo, void *buf, u32 len);

SEC("syscall/kfifo_variable_esize")
int kfifo_variable_esize(struct request *request)
{
	u32 key = 0, size = request->size, esize = request->esize, count;
	struct state_value *value = bpf_map_lookup_elem(&state, &key);
	struct __kfifo fifo;

	if (!value || (size != 16 && size != 32)
#ifndef UNBOUNDED_ESIZE
	    || (esize != 1 && esize != 2)
#endif
	    )
		return -1;
#ifdef INIT_ONLY
	if (request->op != 0)
		return -5;
#elif defined(INIT_IN)
	if (request->op == 2)
		return -5;
#elif defined(INIT_OUT)
	if (request->op == 1)
		return -5;
#endif
	if (request->op == 0) {
		__builtin_memset(value, 0, sizeof(*value));
		value->generation = 2;
#ifdef GENERATED_BINDING
		fifo_bind_from_state(&fifo, value);
		if (__kfifo_init(&fifo, fifo.data, size, esize))
			return -2;
		fifo_commit_to_state(value, &fifo);
#else
		if (__kfifo_init(&fifo, value->data, size, esize))
			return -2;
		value->produced = fifo.in;
		value->consumed = fifo.out;
		value->mask = fifo.mask;
		value->esize = fifo.esize;
#endif
		return fifo.mask;
	}
	if (value->generation != 2 || value->mask != size / esize - 1 ||
	    value->esize != esize ||
	    value->produced - value->consumed > size / esize)
		return -3;
#ifdef GENERATED_BINDING
	fifo_bind_from_state(&fifo, value);
#else
	fifo.in = value->produced;
	fifo.out = value->consumed;
	fifo.mask = value->mask;
	fifo.esize = value->esize;
	fifo.data = value->data;
#endif
	if (request->op == 1) {
		value->source[0] = (unsigned char)request->base;
		value->source[1] = (unsigned char)(request->base + 1);
#ifdef SPECIALIZE_ESIZE
		if (esize == 1) {
			fifo.esize = 1;
			count = __kfifo_in(&fifo, value->source, 1);
		} else {
			fifo.esize = 2;
			count = __kfifo_in(&fifo, value->source, 1);
		}
#else
		count = __kfifo_in(&fifo, value->source, 1);
#endif
	} else if (request->op == 2) {
#ifdef SPECIALIZE_ESIZE
		if (esize == 1) {
			fifo.esize = 1;
			count = __kfifo_out(&fifo, value->dest, 1);
		} else {
			fifo.esize = 2;
			count = __kfifo_out(&fifo, value->dest, 1);
		}
#else
		count = __kfifo_out(&fifo, value->dest, 1);
#endif
	} else {
		return -4;
	}
#ifdef GENERATED_BINDING
	fifo_commit_to_state(value, &fifo);
#else
	value->produced = fifo.in;
	value->consumed = fifo.out;
#endif
	return count;
}

char LICENSE[] SEC("license") = "GPL";
