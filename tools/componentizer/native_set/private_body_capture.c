// SPDX-License-Identifier: GPL-2.0-only
/* Configured source-emission diagnostic, never linked or registered. Include
 * the original translation unit so its private declarations remain in scope;
 * retaining an address emits the original body without rewriting its ABI.
 */
#include EBPFOS_BODY_SOURCE

#define RETAIN_BODY_IMPL(name) \
	static __typeof__(&name) const __used ebpfos_body_##name = &name
#define RETAIN_BODY(name) RETAIN_BODY_IMPL(name)
RETAIN_BODY(EBPFOS_BODY_NAME);
