SHELL := /bin/sh
.DEFAULT_GOAL := all

ROOT := $(CURDIR)
KERNEL := $(ROOT)/kernel
KERNEL_OUT := $(ROOT)/.build/kernel-x86_64
KERNEL_IMAGE ?= $(KERNEL_OUT)/arch/x86/boot/bzImage
INITRAMFS := $(ROOT)/.build/initramfs.cpio.gz
BPFTOOL := $(KERNEL)/tools/bpf/bpftool/bpftool
LIBBPF_OUT := $(ROOT)/.build/libbpf
JOBS ?= $(shell nproc)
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
	@$(PYTHON) -m pytest --guest --kernel-image="$(KERNEL_IMAGE)" --guest-results="$(RESULTS)/$(RUN_ID)" $(if $(GUEST_CONFIG),--guest-config="$(GUEST_CONFIG)",) runtime/tests tests tools/componentizer/tests

.PHONY: all build check-submodule kernel-image bpftool libbpf busybox-kernel

all: build

build: kernel-image

check-submodule:
	@test -f "$(KERNEL)/kernel/ebpfos/Kconfig" || { \
		echo "kernel submodule missing; run git submodule update --init --depth 1" >&2; \
		exit 2; \
	}

kernel-image: check-submodule
	@KERNEL_OUT="$(KERNEL_OUT)" ./scripts/build-kernel-image.sh "$(KERNEL)" "$(JOBS)"

bpftool: check-submodule
	@$(MAKE) -C "$(KERNEL)/tools/bpf/bpftool" -j"$(JOBS)"

libbpf: check-submodule
	@mkdir -p "$(LIBBPF_OUT)"
	@$(MAKE) -C "$(KERNEL)/tools/lib/bpf" OUTPUT="$(LIBBPF_OUT)/" -j"$(JOBS)"

# Minimal kernel (tinyconfig + configs/busybox-minimal.config) that boots a
# static BusyBox in a 4-vCPU KVM guest and runs `echo EBPFOS | cat; cat /hello`.
busybox-kernel: check-submodule
	@KERNEL_OUT="$(ROOT)/.build/kernel-busybox-min" ./scripts/build-busybox-kernel.sh "$(KERNEL)" "$(JOBS)"

# The general Lean project also builds independently of this repository.
LAKE ?= $(if $(wildcard /workspaces/elan/bin/lake),/workspaces/elan/bin/lake,lake)
.PHONY: formal
formal:
	@$(MAKE) -C formal check LAKE="$(LAKE)"
