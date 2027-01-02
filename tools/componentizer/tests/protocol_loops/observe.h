/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef PROTOCOL_OBSERVE_H
#define PROTOCOL_OBSERVE_H
struct cell { unsigned flag, pad; unsigned long long value; };
/* The same source is compiled for BPF and the separate native diagnostic.
 * Its protocol is a concurrent producer clearing flag. No loop counter,
 * timeout, guard or helper is inserted into this source loop.
 */
static __attribute__((always_inline)) inline unsigned observe(volatile struct cell *p)
{
	while (p->flag) { }
	return p->value;
}
#endif
