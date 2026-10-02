// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
typedef unsigned int u32;
#ifdef WIDE_ELEMENT
#define FIFO_BYTES 32
#define FIFO_ESIZE 2
#else
#define FIFO_BYTES 16
#define FIFO_ESIZE 1
#endif

struct __kfifo {
	u32 in, out, mask, esize;
	void *data;
};
struct request {
	u32 size, n, base, op;
#ifdef MULTI_INSTANCE
	u32 slot;
#endif
};
struct state_value {
#if defined(VERSION_TWO_LAYOUT) || defined(VERSION_THREE_LAYOUT)
	u32 generation;
#endif
#ifdef VERSION_THREE_LAYOUT
	u32 consumed, produced, mask, esize;
#define STATE_IN produced
#define STATE_OUT consumed
#else
	u32 in, out, mask, esize;
#define STATE_IN in
#define STATE_OUT out
#endif
#ifdef VERSION_BAD_SEMANTICS
#undef STATE_IN
#undef STATE_OUT
#define STATE_IN out
#define STATE_OUT in
#endif
#ifdef WIDE_SHORT
	unsigned char data[16], guard[16], source[16], dest[16];
#elif defined(WIDE_ELEMENT)
	unsigned char data[32], source[16], dest[16];
#elif defined(SHORT_DATA)
	unsigned char data[8], guard[8], source[16], dest[16];
#else
	unsigned char data[16], source[16], dest[16];
#endif
};
#ifdef GENERATED_BINDING
#include "fifo_binding.h"
#endif
struct {
	__uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
#ifdef MULTI_INSTANCE
	__uint(max_entries, 2);
#else
	__uint(max_entries, 1);
#endif
	__uint(key_size, sizeof(u32));
	__uint(value_size, sizeof(struct state_value));
} state SEC(".maps");
static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *)1;

extern int __kfifo_init(struct __kfifo *fifo, void *buffer,
			unsigned int size, unsigned long esize);
extern u32 __kfifo_in(struct __kfifo *fifo, const void *buf, u32 len);
extern u32 __kfifo_out(struct __kfifo *fifo, void *buf, u32 len);

SEC("syscall/kfifo_lifecycle")
int kfifo_lifecycle(struct request *request)
{
	u32 key = 0, n = request->n;
#ifdef MULTI_INSTANCE
	if (request->slot >= 2)
		return -12;
#ifndef MULTI_INSTANCE_ALIAS
	key = request->slot;
#endif
#endif
	struct state_value *value = bpf_map_lookup_elem(&state, &key);
	struct __kfifo fifo;
	u32 count;

	if (!value || request->size != FIFO_BYTES || n > 16)
		return -1;
#if defined(VERSION_TWO_LAYOUT) || defined(VERSION_THREE_LAYOUT)
	if (request->op != 0 && value->generation != 2)
		return -11;
#endif
	if (request->op == 0) {
		__builtin_memset(value, 0, sizeof(*value));
#if defined(VERSION_TWO_LAYOUT) || defined(VERSION_THREE_LAYOUT)
		value->generation = 2;
#endif
		if (__kfifo_init(&fifo, value->data, FIFO_BYTES, FIFO_ESIZE))
			return -2;
#ifdef GENERATED_BINDING
		fifo_commit_to_state(value, &fifo);
#else
		value->mask = fifo.mask;
		value->esize = fifo.esize;
#endif
		return fifo.mask;
	}
	if (value->mask != 15 || value->esize != FIFO_ESIZE ||
	    value->STATE_IN - value->STATE_OUT > 16)
		return -3;
	if (request->op == 3) {
#ifdef UNIT_REQUEST
		value->STATE_IN = 0xffffffffU;
		value->STATE_OUT = 0xffffffffU;
#else
		value->STATE_IN = 0xfffffff8U;
		value->STATE_OUT = 0xfffffff8U;
#endif
		return 0;
	}
#ifdef GENERATED_BINDING
	fifo_bind_from_state(&fifo, value);
#else
	fifo.in = value->STATE_IN;
	fifo.out = value->STATE_OUT;
	fifo.mask = value->mask;
	fifo.esize = value->esize;
	fifo.data = value->data;
#endif
	if (request->op == 1) {
#ifdef UNIT_REQUEST
		if (n != 1)
			return -8;
#endif
#ifdef EXACT_BATCH
		if (n != 16 || fifo.in != fifo.out)
			return -6;
#endif
		for (int i = 0; i < 16; i++)
#ifdef VERSION_TWO
			value->source[i] = (unsigned char)(request->base + i + 1);
#else
			value->source[i] = (unsigned char)(request->base + i);
#endif
		count = __kfifo_in(&fifo, value->source, n);
	} else if (request->op == 2) {
#ifdef UNIT_REQUEST
		if (n != 1)
			return -9;
#endif
#ifdef EXACT_BATCH
		if (n != 16 || fifo.in - fifo.out != 16)
			return -7;
#endif
		count = __kfifo_out(&fifo, value->dest, n);
#ifndef QUEUE_SEQUENCE
		for (int i = 0; i < 16; i++)
			if (i < count && value->dest[i] != value->source[i])
				return -4;
#endif
	} else {
		return -5;
	}
#ifdef GENERATED_BINDING
	fifo_commit_to_state(value, &fifo);
#else
	value->STATE_IN = fifo.in;
	value->STATE_OUT = fifo.out;
#endif
	return count;
}

char LICENSE[] SEC("license") = "GPL";
