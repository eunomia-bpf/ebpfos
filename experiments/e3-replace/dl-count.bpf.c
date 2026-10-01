// SPDX-License-Identifier: GPL-2.0
/* Native file_operations entry counts during a guest-controlled interval. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>
#include "dl-count.h"

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, __u32);
} armed_classes SEC(".maps");

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, struct e3_dl_counts);
} native_entries SEC(".maps");

static __always_inline struct e3_dl_counts *active(__u32 class)
{
	__u32 key = 0;
	__u32 *armed = bpf_map_lookup_elem(&armed_classes, &key);

	if (!armed || !(*armed & class))
		return 0;
	return bpf_map_lookup_elem(&native_entries, &key);
}

#define COUNT_NATIVE(symbol, class, field) \
SEC("kprobe/" #symbol) \
int count_##symbol(struct pt_regs *ctx) \
{ \
	struct e3_dl_counts *count = active(class); \
	if (count) \
		__sync_fetch_and_add(&count->field, 1); \
	return 0; \
}

COUNT_NATIVE(anon_pipe_read, E3_DL_PIPE, pipe_read)
COUNT_NATIVE(anon_pipe_write, E3_DL_PIPE, pipe_write)
COUNT_NATIVE(pipe_poll, E3_DL_PIPE, pipe_poll)
COUNT_NATIVE(pipe_release, E3_DL_PIPE, pipe_release)
COUNT_NATIVE(shmem_file_read_iter, E3_DL_TMPFS, tmpfs_read)
COUNT_NATIVE(shmem_file_write_iter, E3_DL_TMPFS, tmpfs_write)
COUNT_NATIVE(tty_read, E3_DL_TTY, tty_read)
COUNT_NATIVE(tty_write, E3_DL_TTY, tty_write)
COUNT_NATIVE(tty_poll, E3_DL_TTY, tty_poll)
COUNT_NATIVE(tty_release, E3_DL_TTY, tty_release)

/* /dev/console has a different write entry and delegates to tty_write. */
SEC("kprobe/redirected_tty_write")
int count_redirected_tty_write(struct pt_regs *ctx)
{
	struct e3_dl_counts *count = active(E3_DL_TTY);
	if (count)
		__sync_fetch_and_add(&count->tty_write, 1);
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
