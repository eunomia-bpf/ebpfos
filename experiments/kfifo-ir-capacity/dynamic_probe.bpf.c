// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
typedef unsigned int u32;

struct __kfifo {
	u32 in, out, mask, esize;
	void *data;
};
struct request {
	u32 size;
};
struct state_value {
	u32 generation, consumed, produced, mask, esize;
	unsigned char data[32];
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

SEC("syscall/kfifo_dynamic")
int kfifo_dynamic(struct request *request)
{
	u32 key = 0;
	struct state_value *value = bpf_map_lookup_elem(&state, &key);
	struct __kfifo fifo;
	u32 size = request->size;
	int rc;

	if (!value
#ifndef UNBOUNDED_SIZE
	    || (size != 16 && size != 32)
#endif
	    )
		return -1;
#ifdef GENERATED_BINDING
	fifo_bind_from_state(&fifo, value);
	rc = __kfifo_init(&fifo, fifo.data, size, 2);
#else
	rc = __kfifo_init(&fifo, value->data, size, 2);
#endif
	if (rc)
		return rc;
#ifdef GENERATED_BINDING
	fifo_commit_to_state(value, &fifo);
#else
	value->produced = fifo.in;
	value->consumed = fifo.out;
	value->mask = fifo.mask;
	value->esize = fifo.esize;
#endif
	return fifo.mask;
}

char LICENSE[] SEC("license") = "GPL";
