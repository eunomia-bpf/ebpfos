/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_CLEAN_TMPFS_EXPORT_IMPORT_H
#define EBPFOS_CLEAN_TMPFS_EXPORT_IMPORT_H

#include "state.h"

/* Callers must exclude writes and publication while copying state. */
int ebpfos_tmpfs_snapshot_linux_fd(int fd, struct ebpfos_tmpfs_state *out);
int ebpfos_tmpfs_import_map(int map_fd, const struct ebpfos_tmpfs_state *state);
int ebpfos_tmpfs_export_map(int map_fd, struct ebpfos_tmpfs_state *out);

#endif
