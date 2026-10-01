SHELL := /bin/sh

ROOT := $(CURDIR)
KERNEL := $(ROOT)/kernel
KERNEL_OUT := $(ROOT)/.build/kernel-x86_64
INITRAMFS := $(ROOT)/.build/initramfs.cpio.gz
BPFTOOL := $(KERNEL)/tools/bpf/bpftool/bpftool
LIBBPF_OUT := $(ROOT)/.build/libbpf
JOBS ?= $(shell nproc)
RESULTS ?= $(ROOT)/results
RUN_ID ?= kvm-$(shell date -u +%Y%m%dT%H%M%SZ)

.PHONY: all build check-submodule kernel-image bpftool libbpf bpf-components \
	kvm-test elf-program-set-check component-closure-entrypoints-check \
	koperation-check koperation-donor-check mvp-closure-check mvp-root-check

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

# Canonical execution gate: component runtime tests in a real 4-vCPU KVM guest.
# Owned by lane R (docs/implementation.md); not yet rebuilt for the new design.
kvm-test:
	@echo "kvm-test: being rebuilt by lane R, see docs/implementation.md" >&2; exit 2

elf-program-set-check:
	@./tests/elf-program-set/check.sh

component-closure-entrypoints-check:
	@./tests/component-closure-entrypoints/check.sh

