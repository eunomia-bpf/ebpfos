/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_ELF_H
#define EBPFOS_ELF_H

/* Load one no-relocation ELF section as a RAW_TRACEPOINT-compatible program. */
int ebpfos_load_raw_program(const char *path, const char *section);

#endif
