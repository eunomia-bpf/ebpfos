# SPDX-License-Identifier: GPL-2.0-only
# Reuse the configured kernel tree for userspace workload products.
ROOT := $(abspath $(dir $(realpath $(lastword $(MAKEFILE_LIST))))/../..)
OUT := $(T)/inputs/workloads
.PHONY: all
all: $(OUT)/low-level
$(OUT)/low-level: $(ROOT)/runtime/measure/low_level_workload.c
	mkdir -p $(OUT)
	$(CC) -O2 -static $< -o $@

# E7 uses the producer's userspace headers and libbpf, with its existing
# workload/controller source. The disk is a reusable fixture, not a build tree.
SDK := $(T)/toolchain/llvm-bpf
E7 := $(OUT)/e7
.PHONY: e7-assets
e7-assets: $(E7)/scanner $(E7)/lower.img
$(E7)/scanner: $(ROOT)/experiments/usecases/uc2-agent-self-change/e7-fileattr/workload.c $(ROOT)/runtime/link/kernel_rule.c $(ROOT)/runtime/link/cgroup_rule.c $(wildcard $(ROOT)/runtime/link/*.h) $(SDK)/libbpf/libbpf.a $(ROOT)/runtime/measure/Makefile
	mkdir -p $(E7)
	clang-18 -O2 -static -Wall -Wextra -Werror -D__force= -I$(ROOT) -I$(SDK)/uapi -I$(T)/kernel/tools/include/uapi -I$(T)/kernel/include/uapi -I$(T)/kernel/tools/lib $(filter %.c,$^) $(SDK)/libbpf/libbpf.a -lelf -lz -lzstd -o $@
$(E7)/lower.img:
	mkdir -p $(E7)
	truncate -s 64M $@
	mkfs.ext4 -q -F $@
