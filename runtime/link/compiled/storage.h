/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_STORAGE_H
#define EBPFOS_COMPILED_STORAGE_H
#include "link.h"
struct ebpfos_storage_owner { ebpfos_u64 next_handle; };
struct ebpfos_storage_reference { ebpfos_u64 handle; unsigned int fd,map_id; };
/* Retain a prepared map independently of its code and bootstrap descriptors.
 * The serialized data owner supplies a live map ID while its producer still
 * holds a reference. Acquisition grants a descriptor/lifetime reference only:
 * no typed pointer, layout compatibility, write authority or object discovery.
 * Failure leaves both owner and reference unchanged. */
int ebpfos_storage_acquire(struct ebpfos_storage_owner *,struct ebpfos_storage_reference *,unsigned int map_id);
/* Only the data owner ends this reference's lifetime, after accounting for
 * every data user and future producer. Code removal alone is not data removal.
 * The saved handle prevents delayed release from closing a reused descriptor.
 * A failed close retains the reference for retry. */
int ebpfos_storage_release(struct ebpfos_storage_reference *,ebpfos_u64 expected_handle);
#endif
