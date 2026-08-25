SHELL := /bin/sh

ROOT := $(CURDIR)
KERNEL := $(ROOT)/kernel
KERNEL_OUT := $(ROOT)/.build/kernel-x86_64
BPF_OUT := $(ROOT)/.build/bpf-native
TARGET_TINY_OUT ?= $(ROOT)/.build/kernel-x86_64-target-tiny
TARGET_TINY_SEED_OUT ?= $(ROOT)/.build/kernel-x86_64-target-tiny-seed
TARGET_TINY_INITRAMFS ?= $(ROOT)/.build/target-tiny/initramfs.cpio.gz
TARGET_TINY_RESULT ?= $(ROOT)/results/target-tiny-$(shell date -u +%Y%m%dT%H%M%SZ)
TARGET_TINY_COMPONENT_OUT ?= $(ROOT)/.build/target-tiny/components
TARGET_TINY_COMPONENT_ALT_OUT ?= $(ROOT)/.build/target-tiny/components-alu32-v3
TARGET_TINY_SOURCE_RUNNER_OUT ?= $(ROOT)/.build/target-tiny/ebpfos-target-source-test
TARGET_TINY_RUNTIME_IMAGE_OUT ?= $(ROOT)/.build/target-tiny/runtime-image
TARGET_TINY_RUNTIME_RUNNER_OUT ?= $(ROOT)/.build/target-tiny/ebpfos-target-root-test
INITRAMFS := $(ROOT)/.build/initramfs.cpio.gz
BPFTOOL := $(KERNEL)/tools/bpf/bpftool/bpftool
LIBBPF_OUT := $(ROOT)/.build/libbpf
WHOLE_IMAGE_OUT ?= $(ROOT)/.build/whole-image
WHOLE_IMAGE_OBJTOOL ?= $(KERNEL_OUT)/tools/objtool/objtool
WHOLE_IMAGE_INITRAMFS ?= $(INITRAMFS)
WHOLE_IMAGE_PAGE_OUT ?= $(ROOT)/.build/whole-image-pages
WHOLE_IMAGE_PAGE_SEMANTICS ?= $(ROOT)/tools/component-gen/x86-ebpf-semantics.json
WHOLE_IMAGE_OBJDUMP ?= /usr/bin/objdump
WHOLE_IMAGE_ROOT_PLAN ?= $(ROOT)/.build/whole-image-root-plan.json
JOBS ?= $(shell nproc)
RESULTS ?= $(ROOT)/results
RUN_ID ?= kvm-$(shell date -u +%Y%m%dT%H%M%SZ)

.PHONY: all build check-submodule kernel-image bpftool libbpf bpf-components target-tiny-image target-tiny-kvm target-tiny-components target-tiny-source-image target-tiny-source-kvm target-tiny-runtime-image target-tiny-runtime-kvm kvm-test koperation-check koperation-donor-check mvp-closure-check mvp-root-check source-component-check source-component-graph-check source-state-component-check whole-image-coverage whole-image-root-plan whole-image-koperation-proof whole-image-page-batch whole-image-page-runtime-proof

all: build

build: bpf-components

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

bpf-components: check-submodule
	@./scripts/build-native-bpf.sh "$(KERNEL)" "$(BPF_OUT)"

target-tiny-image: check-submodule
	@TARGET_TINY_SEED_OUT="$(TARGET_TINY_SEED_OUT)" JOBS="$(JOBS)" \
		./scripts/build-target-tiny.sh "$(KERNEL)" \
		"$(TARGET_TINY_OUT)" "$(TARGET_TINY_INITRAMFS)"

target-tiny-kvm: target-tiny-image
	@./scripts/run-target-tiny-qemu.sh "$(TARGET_TINY_OUT)" \
		"$(TARGET_TINY_INITRAMFS)" "$(TARGET_TINY_RESULT)"

target-tiny-components: target-tiny-image
	@./scripts/build-target-tiny-components.sh "$(KERNEL)" \
		"$(TARGET_TINY_OUT)" "$(TARGET_TINY_COMPONENT_OUT)" \
		"$(ROOT)/contracts/source-first/linux-lib-bcd.json"

target-tiny-source-image: target-tiny-components
	@./scripts/build-target-source-runner.sh \
		"$(TARGET_TINY_COMPONENT_OUT)/packages/linux.lib.bcd" \
		"$(TARGET_TINY_SOURCE_RUNNER_OUT)"
	@TARGET_TINY_SOURCE_OBJECT="$(TARGET_TINY_COMPONENT_OUT)/packages/linux.lib.bcd/source-component.bpf.o" \
		TARGET_TINY_SOURCE_RUNNER="$(TARGET_TINY_SOURCE_RUNNER_OUT)" \
		TARGET_TINY_SEED_OUT="$(TARGET_TINY_SEED_OUT)" JOBS="$(JOBS)" \
		./scripts/build-target-tiny.sh "$(KERNEL)" \
		"$(TARGET_TINY_OUT)" "$(TARGET_TINY_INITRAMFS)"

target-tiny-source-kvm: target-tiny-source-image
	@TARGET_TINY_EXPECT_SOURCE=1 ./scripts/run-target-tiny-qemu.sh \
		"$(TARGET_TINY_OUT)" "$(TARGET_TINY_INITRAMFS)" \
		"$(TARGET_TINY_RESULT)"

target-tiny-runtime-image: target-tiny-components
	@SOURCE_COMPONENT_CODEGEN_PROFILE=alu32-v3 \
		./scripts/build-target-tiny-components.sh "$(KERNEL)" \
		"$(TARGET_TINY_OUT)" "$(TARGET_TINY_COMPONENT_ALT_OUT)" \
		"$(ROOT)/contracts/source-first/linux-lib-bcd.json"
	@./scripts/build-target-runtime-image.sh \
		"$(TARGET_TINY_COMPONENT_OUT)/packages/linux.lib.bcd" \
		"$(TARGET_TINY_COMPONENT_ALT_OUT)/packages/linux.lib.bcd" \
		"$(TARGET_TINY_OUT)" "$(TARGET_TINY_RUNTIME_IMAGE_OUT)" \
		"$(TARGET_TINY_RUNTIME_RUNNER_OUT)"
	@TARGET_TINY_RUNTIME_IMAGE="$(TARGET_TINY_RUNTIME_IMAGE_OUT)" \
		TARGET_TINY_RUNTIME_RUNNER="$(TARGET_TINY_RUNTIME_RUNNER_OUT)" \
		TARGET_TINY_SEED_OUT="$(TARGET_TINY_SEED_OUT)" JOBS="$(JOBS)" \
		./scripts/build-target-tiny.sh "$(KERNEL)" \
		"$(TARGET_TINY_OUT)" "$(TARGET_TINY_INITRAMFS)"

target-tiny-runtime-kvm: target-tiny-runtime-image
	@TARGET_TINY_EXPECT_RUNTIME_ROOT=1 ./scripts/run-target-tiny-qemu.sh \
		"$(TARGET_TINY_OUT)" "$(TARGET_TINY_INITRAMFS)" \
		"$(TARGET_TINY_RESULT)"

kvm-test: target-tiny-runtime-kvm

koperation-check:
	@python3 kernel/scripts/ebpfos-koperation-gen-test.py \
		--generator kernel/scripts/ebpfos-koperation-gen.py \
		--spec kernel/kernel/ebpfos/koperation-operations.json

koperation-donor-check:
	@./tests/koperation-donor/check.sh

mvp-closure-check:
	@./tests/mvp-closure/check.sh

mvp-root-check:
	@./tests/mvp-root/check.sh

source-component-check:
	@SOURCE_COMPONENT_KERNEL_OUT="$(KERNEL_OUT)" \
		SOURCE_COMPONENT_INVENTORY="$(WHOLE_IMAGE_OUT)/entities.ndjson" \
		SOURCE_COMPONENT_OUT="$(BPF_OUT)/source-components/linux-lib-bcd" \
		BPFTOOL="$(BPFTOOL)" ./tests/source-component/check.sh

source-component-graph-check:
	@SOURCE_COMPONENT_GRAPH_KERNEL_OUT="$(KERNEL_OUT)" \
		SOURCE_COMPONENT_GRAPH_INVENTORY="$(WHOLE_IMAGE_OUT)/entities.ndjson" \
		SOURCE_COMPONENT_GRAPH_OUT="$(BPF_OUT)/source-graphs/linux-zstd-error" \
		BPFTOOL="$(BPFTOOL)" ./tests/source-component-graph/check.sh

source-state-component-check:
	@SOURCE_STATE_KERNEL_OUT="$(KERNEL_OUT)" \
		SOURCE_STATE_INVENTORY="$(WHOLE_IMAGE_OUT)/entities.ndjson" \
		SOURCE_STATE_OUT="$(BPF_OUT)/source-state/linux-lib-bitrev" \
		BPFTOOL="$(BPFTOOL)" ./tests/source-state-component/check.sh

whole-image-coverage:
	@KERNEL_OUT="$(KERNEL_OUT)" BPF_OUT="$(BPF_OUT)" \
		WHOLE_IMAGE_OUT="$(WHOLE_IMAGE_OUT)" \
		WHOLE_IMAGE_OBJTOOL="$(WHOLE_IMAGE_OBJTOOL)" \
		WHOLE_IMAGE_OBJDUMP="$(WHOLE_IMAGE_OBJDUMP)" \
		WHOLE_IMAGE_INITRAMFS="$(WHOLE_IMAGE_INITRAMFS)" \
		./tests/whole-image/check.sh

whole-image-root-plan:
	@WHOLE_IMAGE_OUT="$(WHOLE_IMAGE_OUT)" \
		WHOLE_IMAGE_ROOT_PLAN="$(WHOLE_IMAGE_ROOT_PLAN)" \
		./tests/whole-image/check-root-plan.sh

whole-image-koperation-proof:
	@WHOLE_IMAGE_OUT="$(WHOLE_IMAGE_OUT)" \
		KOPERATION_GENERATOR_CERTIFICATE="$(KOPERATION_GENERATOR_CERTIFICATE)" \
		KOPERATION_EVIDENCE_CONTRACT="$(KOPERATION_EVIDENCE_CONTRACT)" \
		KOPERATION_RESULTS_DIR="$(KOPERATION_RESULTS_DIR)" \
		KOPERATION_VMLINUX="$(KOPERATION_VMLINUX)" \
		KOPERATION_MODULES_DIR="$(KOPERATION_MODULES_DIR)" \
		KOPERATION_BZIMAGE="$(KOPERATION_BZIMAGE)" \
		KOPERATION_INITRAMFS="$(KOPERATION_INITRAMFS)" \
		KOPERATION_EXPECTED_PARENT="$(KOPERATION_EXPECTED_PARENT)" \
		KOPERATION_EXPECTED_KERNEL="$(KOPERATION_EXPECTED_KERNEL)" \
		KOPERATION_PROOF_CERTIFICATE="$(KOPERATION_PROOF_CERTIFICATE)" \
		KOPERATION_STALE_MANIFEST_DIR="$(KOPERATION_STALE_MANIFEST_DIR)" \
		KOPERATION_LEGACY_CERTIFICATE="$(KOPERATION_LEGACY_CERTIFICATE)" \
		KOPERATION_LEGACY_MANIFEST_DIR="$(KOPERATION_LEGACY_MANIFEST_DIR)" \
		./tests/whole-image/check-koperation-proof.sh

whole-image-page-batch:
	@WHOLE_IMAGE_OUT="$(WHOLE_IMAGE_OUT)" \
		WHOLE_IMAGE_PAGE_OUT="$(WHOLE_IMAGE_PAGE_OUT)" \
		WHOLE_IMAGE_PAGE_SEMANTICS="$(WHOLE_IMAGE_PAGE_SEMANTICS)" \
		WHOLE_IMAGE_VMLINUX="$(KERNEL_OUT)/vmlinux" \
		WHOLE_IMAGE_OBJDUMP="$(WHOLE_IMAGE_OBJDUMP)" \
		./tests/whole-image/check-page-batch.sh

whole-image-page-runtime-proof:
	@WHOLE_IMAGE_OUT="$(WHOLE_IMAGE_OUT)" \
		WHOLE_IMAGE_PAGE_OUT="$(WHOLE_IMAGE_PAGE_OUT)" \
		WHOLE_IMAGE_PAGE_SEMANTICS="$(WHOLE_IMAGE_PAGE_SEMANTICS)" \
		WHOLE_IMAGE_VMLINUX="$(KERNEL_OUT)/vmlinux" \
		WHOLE_IMAGE_OBJDUMP="$(WHOLE_IMAGE_OBJDUMP)" \
		WHOLE_IMAGE_PAGE_RESULT="$(WHOLE_IMAGE_PAGE_RESULT)" \
		WHOLE_IMAGE_PAGE_BZIMAGE="$(WHOLE_IMAGE_PAGE_BZIMAGE)" \
		WHOLE_IMAGE_PAGE_INITRAMFS="$(WHOLE_IMAGE_PAGE_INITRAMFS)" \
		WHOLE_IMAGE_PAGE_EXPECTED_PARENT="$(WHOLE_IMAGE_PAGE_EXPECTED_PARENT)" \
		WHOLE_IMAGE_PAGE_EXPECTED_KERNEL="$(WHOLE_IMAGE_PAGE_EXPECTED_KERNEL)" \
		WHOLE_IMAGE_PAGE_CERTIFICATE="$(WHOLE_IMAGE_PAGE_CERTIFICATE)" \
		./tests/whole-image/check-page-runtime-proof.sh
