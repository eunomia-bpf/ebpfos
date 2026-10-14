// SPDX-License-Identifier: GPL-2.0-only
/* Include the original translation unit so private declarations remain in
 * scope. The single-name diagnostic and bulk native registration modes both
 * retain original bodies and C types without handwritten prototypes.
 */
#include EBPFOS_BODY_SOURCE

#define RETAIN_BODY_IMPL(name) \
	static __typeof__(&name) const __used ebpfos_body_##name = &name
#define RETAIN_BODY(name) RETAIN_BODY_IMPL(name)
#ifdef EBPFOS_BODY_LIST
/* Retain the original logical C prototype even when duplicate header
 * instances make pahole omit FUNC. The existing resolver consumes this
 * exact typed record; no signature or body is rewritten here.
 */
#define NATIVE_FUNCTION(source, native, flags) \
	struct ebpfos_native_proto_##native { __typeof__(&native) fn; }; \
	static const struct ebpfos_native_proto_##native __used \
		ebpfos_native_proto_capture_##native = { .fn = &native };
#include EBPFOS_BODY_LIST
#undef NATIVE_FUNCTION
#else
RETAIN_BODY(EBPFOS_BODY_NAME);
#endif
