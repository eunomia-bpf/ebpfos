# SPDX-License-Identifier: GPL-2.0-only
# Reuse the configured kernel tree for userspace workload products.
ROOT := $(abspath $(dir $(realpath $(lastword $(MAKEFILE_LIST))))/../..)
OUT := $(T)/inputs/workloads
.PHONY: all
all: $(OUT)/low-level
$(OUT)/low-level: $(ROOT)/runtime/measure/low_level_workload.c
	mkdir -p $(OUT)
	$(CC) -O2 -static $< -o $@
