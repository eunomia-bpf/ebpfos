// SPDX-License-Identifier: GPL-2.0-only
/* Retain original header declarations, supplied with the configured kernel's
 * -include options. This object adds types and addresses, never callable code.
 * resolve_btfids still requires the original executable assembly symbol.
 */
#define NATIVE_PROTOTYPE(source) \
	struct ebpfos_native_proto_##source { __typeof__(&source) fn; }; \
	static const struct ebpfos_native_proto_##source __used \
		ebpfos_native_proto_capture_##source = { .fn = &source };
#define NATIVE_FUNCTION(source, native, flags)
#define NATIVE_INLINE_FUNCTION(source, native, flags)
#define NATIVE_STATIC_CALL(source, native, record, field, flags)
#define NATIVE_ALIAS(source, native)
#define NATIVE_ARG(native, index, tag)
#define NATIVE_ENUM_MAX(native, index, record, sentinel)
#define NATIVE_COUNT_MAX(native, index, count)
#define NATIVE_POINTEE_TAG(native, index, tag)
#include <linux/ebpfos_native_set.def>
