# SPDX-License-Identifier: GPL-2.0-only
# Shared persistent SDK fixture and its positive trampoline guest tools.
obj-m := scalar_context_fixture.o
ROOT ?= $(abspath $(dir $(realpath $(lastword $(MAKEFILE_LIST))))/../..)
OUT ?= $(CURDIR)
LIBBPF := $(SDK)/libbpf/libbpf.a
TRAMP_INCLUDES := -I$(SDK)/uapi -I$(SDK)/libbpf -I$(ROOT)/kernel/tools/lib -I/usr/include/x86_64-linux-gnu
.PHONY: trampoline-tools
trampoline-tools: $(OUT)/trampoline-check $(OUT)/trampoline.o
$(OUT)/trampoline-check: $(ROOT)/runtime/tests/scalar_context_check.c $(ROOT)/runtime/tests/scalar_context_trampoline.h $(LIBBPF) $(ROOT)/runtime/tests/scalar_context.mk
	$(CC) -O2 -static -pthread -DTRAMPOLINE_CHECK $(TRAMP_INCLUDES) $< $(LIBBPF) -lelf -lz -lzstd -o $@
$(OUT)/trampoline.o: $(ROOT)/runtime/tests/scalar_context_entry.bpf.c $(ROOT)/runtime/tests/scalar_context.mk
	clang-18 -target bpf -O2 -g -DTRAMPOLINE $(TRAMP_INCLUDES) -c $< -o $@
