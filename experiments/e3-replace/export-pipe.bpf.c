// SPDX-License-Identifier: MIT
/* A read-only BTF probe for the Linux pipe ring. This is diagnostic until
 * the generic object gate quiesces calls for an actual state export. */
#include "vmlinux.h"
#include <bpf/bpf_core_read.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>

extern void *bpf_rdonly_cast(const void *obj, __u32 btf_id) __ksym;

struct pipe_ring_snapshot {
	__u32 valid;
	__u32 head;
	__u32 tail;
	__u32 ring_size;
	__u32 readers;
	__u32 writers;
	__u32 first_len;
	__u32 first_offset;
};

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, struct pipe_ring_snapshot);
} latest_pipe_ring SEC(".maps");

SEC("kprobe/anon_pipe_read")
int export_pipe_ring(struct pt_regs *ctx)
{
	struct kiocb *iocb = (struct kiocb *)PT_REGS_PARM1(ctx);
	struct pipe_inode_info *pipe;
	struct pipe_buffer *bufs;
	struct pipe_ring_snapshot *snapshot;
	struct file *file;
	__u32 key = 0;
	__u64 head_tail;
	__u32 head, tail, ring_size;

	snapshot = bpf_map_lookup_elem(&latest_pipe_ring, &key);
	if (!snapshot)
		return 0;
	file = BPF_CORE_READ(iocb, ki_filp);
	if (!file)
		return 0;
	pipe = BPF_CORE_READ(file, private_data);
	pipe = bpf_rdonly_cast(pipe,
		bpf_core_type_id_kernel(struct pipe_inode_info));
	if (!pipe)
		return 0;
	/* The ring index is anonymous in kernel BTF; max_usage follows it. */
	if (bpf_probe_read_kernel(&head_tail, sizeof(head_tail),
		(char *)pipe + bpf_core_field_offset(struct pipe_inode_info,
			max_usage) - sizeof(union pipe_index)))
		return 0;
	head = (__u32)head_tail;
	tail = (__u32)(head_tail >> 32);
	ring_size = BPF_CORE_READ(pipe, ring_size);
	snapshot->valid = 1;
	snapshot->head = head;
	snapshot->tail = tail;
	snapshot->ring_size = ring_size;
	snapshot->readers = BPF_CORE_READ(pipe, readers);
	snapshot->writers = BPF_CORE_READ(pipe, writers);
	snapshot->first_len = 0;
	snapshot->first_offset = 0;
	if (head != tail && ring_size && ring_size <= 256) {
		struct pipe_buffer first = {};

		bufs = BPF_CORE_READ(pipe, bufs);
		if (bufs && !bpf_probe_read_kernel(&first, sizeof(first),
						bufs + (tail & (ring_size - 1)))) {
			snapshot->first_len = first.len;
			snapshot->first_offset = first.offset;
		}
	}
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
