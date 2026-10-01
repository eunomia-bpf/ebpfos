/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_E3_DL_COUNT_H
#define EBPFOS_E3_DL_COUNT_H

enum e3_dl_class {
	E3_DL_PIPE = 1,
	E3_DL_TMPFS = 2,
	E3_DL_TTY = 4,
};

struct e3_dl_counts {
	unsigned long long pipe_read, pipe_write, pipe_poll, pipe_release;
	unsigned long long tmpfs_read, tmpfs_write;
	unsigned long long tty_read, tty_write, tty_poll, tty_release;
};

struct e3_dl_probe;

/* Attach before replacement; arm only after all three classes are routed. */
struct e3_dl_probe *e3_dl_open(const char *object_path);
int e3_dl_arm(struct e3_dl_probe *probe, unsigned int classes);
int e3_dl_snapshot(struct e3_dl_probe *probe, struct e3_dl_counts *counts);
void e3_dl_close(struct e3_dl_probe *probe);

#endif
