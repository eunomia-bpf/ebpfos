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

.PHONY: all build check-submodule kernel-image bpftool libbpf kvm-test elf-program-set-check component-closure-entrypoints-check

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

# Component runtime diagnostics and real component calls in 4-vCPU KVM guests.
kvm-test:
	@nice -n 10 $(MAKE) JOBS=4 KERNEL_OUT="$(ROOT)/.build/kvm-test-kernel-x86_64" kernel-image
	@./runtime/kvm-test.sh "$(ROOT)/.build/kvm-test-kernel-x86_64" "$(RESULTS)/kvm-test-$(shell date -u +%Y%m%dT%H%M%SZ)"

elf-program-set-check:
	@./tests/elf-program-set/check.sh

component-closure-entrypoints-check:
	@./tests/component-closure-entrypoints/check.sh
