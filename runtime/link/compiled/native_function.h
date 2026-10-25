/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_NATIVE_FUNCTION_H
#define EBPFOS_NATIVE_FUNCTION_H
#include "tracing.h"
enum ebpfos_native_function_operation {
 EBPFOS_NATIVE_FUNCTION_BIND,
 EBPFOS_NATIVE_FUNCTION_UPDATE,
 EBPFOS_NATIVE_FUNCTION_REMOVE
};
/* One serialized owner supplies already verified, prototype-compatible code.
 * The same protocol is used for every symbol; ordinary calls never consult it.
 * This changes code only. It does not migrate shared layouts or undo effects. */
struct ebpfos_native_function_request {
 ebpfos_u64 epoch;
 unsigned operation,program_fd,attachment_type;
 int result;
};
int ebpfos_native_function_apply(struct ebpfos_tracing_binding *,
 struct ebpfos_native_function_request *);
#endif
