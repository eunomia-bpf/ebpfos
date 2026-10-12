/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PROTO_ENTRY_DRAIN_SCALING_H
#define PROTO_ENTRY_DRAIN_SCALING_H
#include "execution.h"
#define ENTRY_MAX 128
#define ENTRY_VERSION 41
struct request { unsigned int operation, entries; };
enum operation { SETUP, RESERVE, CLOSE, SCAN, COMPLETE, REOPEN, EMPTY };
struct scaling_data {
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding bindings[ENTRY_MAX];
 struct ebpfos_execution_slot slots[ENTRY_MAX];
 struct ebpfos_drain_scan scan;
 ebpfos_u64 elapsed_ns;
 int result;
};
extern struct scaling_data scaling_data;
int scaling_entry(const struct request *);
#endif
