// SPDX-License-Identifier: GPL-2.0-only
// Native backing for generated, image-typed call frames. Only the generated
// typed acquire/release entries are kfuncs; these untyped internals are not.
#include <linux/slab.h>

void *__ebpfos_native_frame_alloc(unsigned long size)
{
	return kzalloc(size, GFP_ATOMIC);
}

void __ebpfos_native_frame_free(void *frame)
{
	kfree(frame);
}
