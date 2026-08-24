SHELL := /bin/sh

ROOT := $(CURDIR)
KERNEL := $(ROOT)/kernel
KERNEL_OUT := $(ROOT)/.build/kernel-x86_64
BPF_OUT := $(ROOT)/.build/bpf-native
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
TLA_TOOLS := $(ROOT)/.build/tools/tla2tools.jar
TLA_TOOLS_URL := https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar
TLA_TOOLS_SHA256 := 936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88
JOBS ?= $(shell nproc)
RESULTS ?= $(ROOT)/results
RUN_ID ?= kvm-$(shell date -u +%Y%m%dT%H%M%SZ)

.PHONY: all build check-submodule kernel-image bpftool libbpf bpf-components initramfs kvm-test executor-root-check file-graph-check koperation-check koperation-donor-check marker-transport-check mvp-closure-check mvp-root-check source-component-check source-component-graph-check source-state-component-check whole-image-coverage whole-image-root-plan whole-image-koperation-proof whole-image-page-batch whole-image-page-runtime-proof formal-setup formal-check formal-coverage formal-mutants

all: build

build: initramfs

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

bpf-components: kernel-image bpftool
	@BPFTOOL="$(BPFTOOL)" VMLINUX="$(KERNEL_OUT)/vmlinux" \
		./scripts/build-native-bpf.sh "$(KERNEL)" "$(BPF_OUT)"

initramfs: bpf-components libbpf
	@EBPFOS_BPF_DIR="$(BPF_OUT)" EBPFOS_LIBBPF="$(LIBBPF_OUT)/libbpf.a" \
		EBPFOS_VMLINUX="$(KERNEL_OUT)/vmlinux" EBPFOS_BPFTOOL="$(BPFTOOL)" \
		./scripts/build-initramfs.sh "$(INITRAMFS)"

kvm-test: initramfs
	@KERNEL_OUT="$(KERNEL_OUT)" RUN_ID="$(RUN_ID)" RESULTS="$(RESULTS)" \
		./scripts/run-qemu.sh "$(KERNEL)" "$(INITRAMFS)" kvm

executor-root-check: bpftool
	@EXECUTOR_ROOT_VMLINUX="$(KERNEL_OUT)/vmlinux" BPFTOOL="$(BPFTOOL)" \
		./tests/executor-root/check.sh

file-graph-check:
	@./tests/file-graph/check.sh

koperation-check:
	@python3 kernel/scripts/ebpfos-koperation-gen-test.py \
		--generator kernel/scripts/ebpfos-koperation-gen.py \
		--spec kernel/kernel/ebpfos/koperation-operations.json

koperation-donor-check:
	@./tests/koperation-donor/check.sh

marker-transport-check:
	@./tests/marker-transport/check.sh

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

formal-setup:
	@mkdir -p "$(dir $(TLA_TOOLS))"
	@curl -fL "$(TLA_TOOLS_URL)" -o "$(TLA_TOOLS).tmp"
	@printf '%s  %s\n' "$(TLA_TOOLS_SHA256)" "$(TLA_TOOLS).tmp" | sha256sum -c -
	@mv "$(TLA_TOOLS).tmp" "$(TLA_TOOLS)"

formal-check:
	@./formal/static-check.sh
	@test -f "$(TLA_TOOLS)" || { \
		echo "missing .build/tools/tla2tools.jar; run make formal-setup" >&2; \
		exit 2; \
	}
	@cd formal && ./run-tlc.sh "$(TLA_TOOLS)" \
		-config EpochReplace.cfg EpochReplace.tla
	@./formal/check-streaming.sh "$(TLA_TOOLS)" check
	@./formal/check-recovery.sh "$(TLA_TOOLS)" check
	@./formal/check-provider-split.sh "$(TLA_TOOLS)" check
	@./formal/check-component-graph-publish.sh "$(TLA_TOOLS)" check

formal-coverage:
	@./formal/static-check.sh
	@test -f "$(TLA_TOOLS)" || { \
		echo "missing .build/tools/tla2tools.jar; run make formal-setup" >&2; \
		exit 2; \
	}
	@cd formal && ./run-tlc.sh "$(TLA_TOOLS)" -coverage 1 \
		-config EpochReplace.cfg EpochReplace.tla
	@./formal/check-streaming.sh "$(TLA_TOOLS)" coverage
	@./formal/check-streaming.sh "$(TLA_TOOLS)" witness
	@./formal/check-recovery.sh "$(TLA_TOOLS)" coverage
	@./formal/check-recovery.sh "$(TLA_TOOLS)" witness
	@./formal/check-provider-split.sh "$(TLA_TOOLS)" coverage
	@./formal/check-provider-split.sh "$(TLA_TOOLS)" witness
	@./formal/check-component-graph-publish.sh "$(TLA_TOOLS)" coverage
	@./formal/check-component-graph-publish.sh "$(TLA_TOOLS)" witness

formal-mutants:
	@test -f "$(TLA_TOOLS)" || { \
		echo "missing .build/tools/tla2tools.jar; run make formal-setup" >&2; \
		exit 2; \
	}
	@./formal/check-mutants.sh "$(TLA_TOOLS)"
	@./formal/check-provider-split.sh "$(TLA_TOOLS)" mutants
	@./formal/check-component-graph-publish.sh "$(TLA_TOOLS)" mutants
