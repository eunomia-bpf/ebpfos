SHELL := /bin/sh
.DEFAULT_GOAL := all

ROOT := $(CURDIR)
KERNEL := $(ROOT)/kernel
LANE ?= IMAGE
BUILD_ROOT ?= /workspaces/$(LANE)-inputs/build
KERNEL_OUT ?= $(BUILD_ROOT)
KERNEL_IMAGE ?= $(KERNEL_OUT)/arch/x86/boot/bzImage
INITRAMFS ?= $(BUILD_ROOT)/initramfs.cpio.gz
BPFTOOL_OUT ?= $(BUILD_ROOT)/bpftool
BPFTOOL ?= $(BPFTOOL_OUT)/bpftool
LIBBPF_OUT ?= $(BUILD_ROOT)/libbpf
JOBS ?= $(shell nproc)
RUNG ?= 01-minimal
RESULTS ?= $(ROOT)/results
RUN_ID ?= kvm-$(shell date -u +%Y%m%dT%H%M%SZ)
PYTHON ?= python3
LIT ?= $(PYTHON) -c 'from lit.main import main; main()'
LIT_JOBS ?= 2

.PHONY: test host-test compiler-test kvm-test

# TESTLOCK: the operator requires one full test run at a time.
test:
	@mkdir -p /workspaces/.agent-state/locks
	+@flock --close /workspaces/.agent-state/locks/make-test.lock $(MAKE) host-test compiler-test

host-test:
	@$(PYTHON) -m pytest

compiler-test:
	@$(LIT) -j$(LIT_JOBS) -v tests/compiler

kvm-test:
	@$(PYTHON) -m pytest --guest --kernel-image="$(KERNEL_IMAGE)" --guest-results="$(RESULTS)/$(RUN_ID)" $(if $(GUEST_CONFIG),--guest-config="$(GUEST_CONFIG)",) runtime/tests tests tools/componentizer/tests tools/aot

.PHONY: all build check-submodule kernel-image bpftool libbpf busybox-kernel

all: build

build: kernel-image

check-submodule:
	@test -f "$(KERNEL)/kernel/ebpfos/Kconfig" || { \
		echo "kernel submodule missing; run git submodule update --init --depth 1" >&2; \
		exit 2; \
	}

kernel-image: check-submodule
	@$(PYTHON) -m tools.eval measure --rung "$(RUNG)" --kernel-source "$(KERNEL)" --jobs "$(JOBS)"

bpftool: check-submodule
	@mkdir -p "$(BPFTOOL_OUT)"
	@$(PYTHON) -m tools.jobs submit --light --lane "$(LANE)" -- make -C "$(KERNEL)/tools/bpf/bpftool" OUTPUT="$(BPFTOOL_OUT)/" -j"$(JOBS)"

libbpf: check-submodule
	@mkdir -p "$(LIBBPF_OUT)"
	@$(PYTHON) -m tools.jobs submit --light --lane "$(LANE)" -- make -C "$(KERNEL)/tools/lib/bpf" OUTPUT="$(LIBBPF_OUT)/" -j"$(JOBS)"

# Fresh outputs start at tinyconfig + configs/busybox-minimal.config.
# Existing outputs retain their supplied configuration and incremental build.
busybox-kernel: check-submodule
	@$(PYTHON) -m tools.eval measure --rung "$(RUNG)" --kernel-source "$(KERNEL)" --jobs "$(JOBS)"

# The general Lean project also builds independently of this repository.
LAKE ?= $(if $(wildcard /workspaces/elan/bin/lake),/workspaces/elan/bin/lake,lake)
.PHONY: formal
formal:
	@$(MAKE) -C formal check LAKE="$(LAKE)"
