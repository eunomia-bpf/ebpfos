/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_E3_LINUX_PIPE_EXPORT_H
#define EBPFOS_E3_LINUX_PIPE_EXPORT_H
#include <stdint.h>
#include "../../components/clean/pipe/state.h"
int e3_export_linux_pipe(int read_fd, uint32_t readers, uint32_t writers,
			 struct ebpfos_pipe_v1_state *state);
#endif
