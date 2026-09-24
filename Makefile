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
SELFHOST_SUCCESSOR_OUT ?= $(ROOT)/.build/kernel-x86_64-selfhost-successor
SELFHOST_SUCCESSOR_BUILD_ROOT ?= $(ROOT)/.build
SELFHOST_SUCCESSOR_INVENTORY ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-kbuild-closure
SELFHOST_SUCCESSOR_CLOSURE ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-llvm-closure
SELFHOST_SUCCESSOR_KOPERATION_CLOSURE ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-koperation-closure
SELFHOST_SUCCESSOR_COMPONENT_GRAPH ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-component-graph
SELFHOST_SUCCESSOR_CANONICAL_PROVIDERS ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-canonical-providers
SELFHOST_SUCCESSOR_LOAD_IMAGE ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-load-image
SELFHOST_SUCCESSOR_CONTRACT_SOURCE_IMAGE ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-contract-source-image
SELFHOST_SUCCESSOR_ENTRYPOINT_CONTRACTS ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-entrypoint-contracts
SELFHOST_SUCCESSOR_ENTRYPOINT_ROLE_CONTRACT ?= $(SELFHOST_SUCCESSOR_ENTRYPOINT_CONTRACTS)/entrypoint-role-contract.json
SELFHOST_SUCCESSOR_CONTINUATION_EDGE_CONTRACT ?= $(SELFHOST_SUCCESSOR_ENTRYPOINT_CONTRACTS)/continuation-edge-contract.json
SELFHOST_SUCCESSOR_COMPILER_OUT ?= $(ROOT)/.build/kernel-x86_64-selfhost-compiler
SELFHOST_SUCCESSOR_PROVENANCE_PASS ?= $(ROOT)/.build/selfhost-successor-tools/ebpfos-pointer-provenance
SELFHOST_SUCCESSOR_RUNTIME_VIRTUAL_BASE ?= 0xffffffff90000000
SELFHOST_SUCCESSOR_RUNTIME_ARENA_BYTES ?= 33554432
SELFHOST_SUCCESSOR_PORTALS ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-portals
SELFHOST_SUCCESSOR_VERIFIER ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-verifier
SELFHOST_SUCCESSOR_EXECUTOR ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-executor
SELFHOST_SUCCESSOR_RUNTIME ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-runtime
SELFHOST_SUCCESSOR_ROLE_PROGRAM_SET ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-role-program-set
SELFHOST_SUCCESSOR_ROLE_UNIT_DIR ?=
SELFHOST_SUCCESSOR_ROLE_UNIT_INPUTS ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-role-unit
SELFHOST_SUCCESSOR_ROLE_UNIT_PROGRAM ?= $(SELFHOST_SUCCESSOR_ROLE_UNIT_INPUTS)/unit-program.bin
SELFHOST_SUCCESSOR_ROLE_UNIT_SUBPROGRAMS ?= $(SELFHOST_SUCCESSOR_ROLE_UNIT_INPUTS)/unit-subprograms.json
SELFHOST_SUCCESSOR_ROLE_UNIT_LAYOUT ?= $(SELFHOST_SUCCESSOR_ROLE_UNIT_INPUTS)/unit-layout.json
SELFHOST_SUCCESSOR_ROLE_REQUESTS ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-role-requests
SELFHOST_SUCCESSOR_ROLE_ARTIFACTS ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-role-artifacts
SELFHOST_SUCCESSOR_UPSTREAM_JIT_COMPILER ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/ebpfos-upstream-jit-compiler
SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET ?= $(SELFHOST_SUCCESSOR_ROLE_PROGRAM_SET)/entrypoint-program-members.json
SELFHOST_SUCCESSOR_CONTINUATION_EDGES ?= $(SELFHOST_SUCCESSOR_ROLE_PROGRAM_SET)/runtime-continuation-edges.json
SELFHOST_SUCCESSOR_DONOR_CONTRACT ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-donor-contract
SELFHOST_SUCCESSOR_DONOR_LOADER ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-donor-loader
SELFHOST_DONOR_OUT ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/kernel-x86_64-selfhost-donor
SELFHOST_DONOR_SEED_OUT ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/kernel-x86_64-selfhost-donor-seed
SELFHOST_DONOR_INITRAMFS ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-donor/initramfs.cpio.gz
SELFHOST_STAGE_RESULT ?= $(ROOT)/results/selfhost-successor-stage-$(shell date -u +%Y%m%dT%H%M%SZ)
SELFHOST_SUCCESSOR_STACK_ARENA_BYTES ?= 32768
SELFHOST_SUCCESSOR_BPF_CLANG ?= /usr/bin/clang
SELFHOST_SUCCESSOR_BPF_FRAME_BYTES ?= 2048
SELFHOST_SUCCESSOR_MAX_CALL_DEPTH ?= 16
SELFHOST_SUCCESSOR_MAX_STEPS ?= 250000000
SELFHOST_SUCCESSOR_BUSYBOX ?= /usr/bin/busybox
SELFHOST_SUCCESSOR_IMMUTABLE_RAMFS ?= $(SELFHOST_SUCCESSOR_BUILD_ROOT)/selfhost-successor-immutable-ramfs
SELFHOST_SUCCESSOR_RAMFS_INPUT ?= $(ROOT)/tests/target-immutable-ramfs/fixtures/ramfs-input.json
SELFHOST_SUCCESSOR_WORKLOAD_FIXTURES ?= $(ROOT)/tests/target-immutable-ramfs/fixtures/workloads.json
SELFHOST_SUCCESSOR_WORKLOAD_ID ?=
SELFHOST_SUCCESSOR_EXPECT_WORKLOAD ?= $(if $(strip $(SELFHOST_SUCCESSOR_WORKLOAD_ID)),1,0)
# A workload oracle is only observable after root publication commits, and the
# stage script runs the publication monitor only in commit mode.  Deriving the
# default from the workload expectation keeps the declared workload KVM path
# from passing with business_oracle=NOT_EXECUTED.
SELFHOST_SUCCESSOR_COMMIT ?= $(SELFHOST_SUCCESSOR_EXPECT_WORKLOAD)
INITRAMFS := $(ROOT)/.build/initramfs.cpio.gz
BPFTOOL := $(KERNEL)/tools/bpf/bpftool/bpftool
LIBBPF_OUT := $(ROOT)/.build/libbpf
WHOLE_IMAGE_OUT ?= $(ROOT)/.build/whole-image
WHOLE_IMAGE_OBJTOOL ?= $(KERNEL_OUT)/tools/objtool/objtool
WHOLE_IMAGE_INITRAMFS ?= $(INITRAMFS)
WHOLE_IMAGE_PAGE_OUT ?= $(ROOT)/.build/whole-image-pages
WHOLE_IMAGE_PAGE_SEMANTICS ?= $(ROOT)/tools/component-gen/x86-ebpf-semantics.json
SELFHOST_SUCCESSOR_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-semantic-extension.json
SELFHOST_SUCCESSOR_CONTROL_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-control-semantic-extension.json
SELFHOST_SUCCESSOR_ALU_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-alu-semantic-extension.json
SELFHOST_SUCCESSOR_ALU_EXTRA_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-alu-extra-semantic-extension.json
SELFHOST_SUCCESSOR_SCALAR_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-scalar-semantic-extension.json
SELFHOST_SUCCESSOR_INDIRECT_CONTROL_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-indirect-control-semantic-extension.json
SELFHOST_SUCCESSOR_SYSTEM_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-system-semantic-extension.json
SELFHOST_SUCCESSOR_VECTOR_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-vector-semantic-extension.json
SELFHOST_SUCCESSOR_INLINE_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-inline-semantic-extension.json
SELFHOST_SUCCESSOR_EXECUTOR_SEMANTIC_EXTENSION ?= $(ROOT)/tools/component-gen/target-x86-executor-semantic-extension.json
WHOLE_IMAGE_OBJDUMP ?= /usr/bin/objdump
WHOLE_IMAGE_ROOT_PLAN ?= $(ROOT)/.build/whole-image-root-plan.json
JOBS ?= $(shell nproc)
RESULTS ?= $(ROOT)/results
RUN_ID ?= kvm-$(shell date -u +%Y%m%dT%H%M%SZ)

.PHONY: all build check-submodule kernel-image bpftool libbpf bpf-components target-tiny-image target-tiny-kvm target-tiny-components target-tiny-source-image target-tiny-source-kvm target-tiny-runtime-image target-tiny-runtime-kvm selfhost-successor-kbuild selfhost-successor-inventory selfhost-successor-closure selfhost-successor-koperation-closure selfhost-successor-component-graph selfhost-successor-canonical-providers selfhost-successor-compiler-kernel selfhost-successor-provenance-pass selfhost-successor-contract-source-image selfhost-successor-entrypoint-contracts selfhost-successor-load-image selfhost-successor-portals selfhost-successor-verifier selfhost-successor-executor selfhost-successor-immutable-ramfs selfhost-successor-component-inputs selfhost-successor-role-unit selfhost-successor-role-requests selfhost-successor-role-artifacts selfhost-successor-role-program-set selfhost-successor-runtime selfhost-successor-runtime-probe selfhost-successor-donor-contract selfhost-successor-donor-loader selfhost-successor-stage-image selfhost-successor-stage-kvm selfhost-successor-closure-check selfhost-successor-stage-precondition-check elf-program-set-check kvm-test koperation-check koperation-donor-check mvp-closure-check mvp-root-check source-component-check source-component-graph-check source-state-component-check whole-image-coverage whole-image-root-plan whole-image-koperation-proof whole-image-page-batch whole-image-page-runtime-proof
.PHONY: kvm-test-busybox-check

all: build

elf-program-set-check:
	@./tests/elf-program-set/check.sh

selfhost-successor-stage-precondition-check:
	@./tests/selfhost-successor-stage-preconditions/check.sh

component-closure-entrypoints-check:
	@./tests/component-closure-entrypoints/check.sh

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

# Repository acceptance gate: each declared successor BusyBox workload must run
# in a real four-vCPU successor KVM guest and produce its own observed workload
# oracle.  The runner stops at the first workload that fails, so the gate only
# passes when every workload executed the successor implementation and emitted
# the exact application bytes.  Proxy or diagnostic-only evidence cannot pass.
kvm-test:
	@SELFHOST_KVM_TEST_RUNS="$(RESULTS)/$(RUN_ID)" \
		./scripts/run-kvm-test-busybox.sh

kvm-test-busybox-check:
	@./tests/kvm-test-busybox/check.sh

selfhost-successor-kbuild: check-submodule
	@JOBS="$(JOBS)" ./scripts/build-selfhost-successor-closure.sh \
		"$(KERNEL)" "$(SELFHOST_SUCCESSOR_OUT)"

selfhost-successor-inventory: selfhost-successor-kbuild
	@mkdir -p "$(SELFHOST_SUCCESSOR_BUILD_ROOT)"
	@python3 tools/component-gen/target_source_inventory.py \
		--kernel "$(KERNEL)" --kernel-out "$(SELFHOST_SUCCESSOR_OUT)" \
		--output "$(SELFHOST_SUCCESSOR_INVENTORY)" --all-kbuild

selfhost-successor-closure: selfhost-successor-inventory
	@python3 tools/component-gen/target_source_closure.py --root "$(ROOT)" \
		--kernel "$(KERNEL)" --kernel-out "$(SELFHOST_SUCCESSOR_OUT)" \
		--inventory "$(SELFHOST_SUCCESSOR_INVENTORY)" \
		--output "$(SELFHOST_SUCCESSOR_CLOSURE)" --clang /usr/bin/clang \
		--successor-stack-arena-bytes "$(SELFHOST_SUCCESSOR_STACK_ARENA_BYTES)" \
		--jobs "$(JOBS)"

selfhost-successor-koperation-closure: selfhost-successor-closure
	@python3 tools/component-gen/target_koperation_closure.py \
		--kernel-out "$(SELFHOST_SUCCESSOR_OUT)" \
		--inventory "$(SELFHOST_SUCCESSOR_INVENTORY)" \
		--source-closure "$(SELFHOST_SUCCESSOR_CLOSURE)" \
		--semantics "$(WHOLE_IMAGE_PAGE_SEMANTICS)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_CONTROL_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_ALU_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_ALU_EXTRA_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_SCALAR_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_INDIRECT_CONTROL_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_SYSTEM_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_VECTOR_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_INLINE_SEMANTIC_EXTENSION)" \
		--clang-x86 /usr/bin/clang \
		--objdump "$(WHOLE_IMAGE_OBJDUMP)" \
		--output "$(SELFHOST_SUCCESSOR_KOPERATION_CLOSURE)"

selfhost-successor-component-graph: selfhost-successor-koperation-closure
	@python3 tools/component-gen/target_component_graph.py \
		--source-closure "$(SELFHOST_SUCCESSOR_CLOSURE)" \
		--koperation-closure "$(SELFHOST_SUCCESSOR_KOPERATION_CLOSURE)" \
		--kernel-out "$(SELFHOST_SUCCESSOR_OUT)" \
		--successor-stack-arena-bytes "$(SELFHOST_SUCCESSOR_STACK_ARENA_BYTES)" \
		--output "$(SELFHOST_SUCCESSOR_COMPONENT_GRAPH)"

selfhost-successor-canonical-providers: selfhost-successor-component-graph
	@python3 tools/component-gen/target_component_providers.py \
		--component-graph "$(SELFHOST_SUCCESSOR_COMPONENT_GRAPH)" \
		--source-closure "$(SELFHOST_SUCCESSOR_CLOSURE)" \
		--successor-stack-arena-bytes "$(SELFHOST_SUCCESSOR_STACK_ARENA_BYTES)" \
		--output "$(SELFHOST_SUCCESSOR_CANONICAL_PROVIDERS)"

selfhost-successor-compiler-kernel: bpftool
	@BPFTOOL="$(BPFTOOL)" JOBS="$(JOBS)" \
		./scripts/build-selfhost-successor-compiler-kernel.sh \
		"$(KERNEL)" "$(SELFHOST_SUCCESSOR_COMPILER_OUT)"

.PHONY: selfhost-successor-upstream-jit-compiler
selfhost-successor-upstream-jit-compiler:
	@./scripts/build-upstream-jit-compiler.sh \
		"$(KERNEL)" "$(SELFHOST_SUCCESSOR_UPSTREAM_JIT_COMPILER)"

selfhost-successor-provenance-pass:
	@mkdir -p "$(dir $(SELFHOST_SUCCESSOR_PROVENANCE_PASS))"
	@clang++ -std=c++17 \
		tools/component-gen/ebpfos_pointer_provenance_pass.cpp \
		$$(llvm-config --cxxflags --ldflags) -l:libLLVM.so.18.1 \
		-o "$(SELFHOST_SUCCESSOR_PROVENANCE_PASS)"

selfhost-successor-contract-source-image: selfhost-successor-canonical-providers selfhost-successor-compiler-kernel selfhost-successor-provenance-pass
	@python3 tools/component-gen/target_successor_image.py \
		--clang-bpf "$(SELFHOST_SUCCESSOR_BPF_CLANG)" \
		--component-graph "$(SELFHOST_SUCCESSOR_COMPONENT_GRAPH)" \
		--canonical-providers "$(SELFHOST_SUCCESSOR_CANONICAL_PROVIDERS)" \
		--koperation-closure "$(SELFHOST_SUCCESSOR_KOPERATION_CLOSURE)" \
		--kernel-out "$(SELFHOST_SUCCESSOR_OUT)" \
		--bpftool "$(BPFTOOL)" \
		--llvm-pointer-provenance-pass "$(SELFHOST_SUCCESSOR_PROVENANCE_PASS)" \
		--llvm-pointer-provenance-vmlinux "$(SELFHOST_SUCCESSOR_COMPILER_OUT)/vmlinux" \
		--llvm-pointer-provenance-runtime-base "$(SELFHOST_SUCCESSOR_RUNTIME_VIRTUAL_BASE)" \
		--llvm-pointer-provenance-runtime-bytes "$(SELFHOST_SUCCESSOR_RUNTIME_ARENA_BYTES)" \
		--successor-stack-arena-bytes "$(SELFHOST_SUCCESSOR_STACK_ARENA_BYTES)" \
		--output "$(SELFHOST_SUCCESSOR_CONTRACT_SOURCE_IMAGE)"

selfhost-successor-entrypoint-contracts: selfhost-successor-contract-source-image
	@python3 tools/component-gen/target_upstream_jit_request.py \
		--entrypoint-continuation-contract-source-image "$(SELFHOST_SUCCESSOR_CONTRACT_SOURCE_IMAGE)" \
		$(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)),--entrypoint-verifier-unit-manifest "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)/component-verifier-unit.manifest.json",) \
		--output "$(SELFHOST_SUCCESSOR_ENTRYPOINT_CONTRACTS)"

selfhost-successor-load-image: selfhost-successor-canonical-providers selfhost-successor-compiler-kernel selfhost-successor-provenance-pass $(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)),selfhost-successor-entrypoint-contracts)
	@python3 tools/component-gen/target_successor_image.py \
		--clang-bpf "$(SELFHOST_SUCCESSOR_BPF_CLANG)" \
		--component-graph "$(SELFHOST_SUCCESSOR_COMPONENT_GRAPH)" \
		--canonical-providers "$(SELFHOST_SUCCESSOR_CANONICAL_PROVIDERS)" \
		--koperation-closure "$(SELFHOST_SUCCESSOR_KOPERATION_CLOSURE)" \
		--kernel-out "$(SELFHOST_SUCCESSOR_OUT)" \
		--bpftool "$(BPFTOOL)" \
		--llvm-pointer-provenance-pass "$(SELFHOST_SUCCESSOR_PROVENANCE_PASS)" \
		--llvm-pointer-provenance-vmlinux "$(SELFHOST_SUCCESSOR_COMPILER_OUT)/vmlinux" \
		--llvm-pointer-provenance-runtime-base "$(SELFHOST_SUCCESSOR_RUNTIME_VIRTUAL_BASE)" \
		--llvm-pointer-provenance-runtime-bytes "$(SELFHOST_SUCCESSOR_RUNTIME_ARENA_BYTES)" \
		$(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)),--entrypoint-program "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)/component-verifier-unit.manifest.json" --entrypoint-role-contract "$(SELFHOST_SUCCESSOR_ENTRYPOINT_ROLE_CONTRACT)" --continuation-edge-contract "$(SELFHOST_SUCCESSOR_CONTINUATION_EDGE_CONTRACT)",) \
		--successor-stack-arena-bytes "$(SELFHOST_SUCCESSOR_STACK_ARENA_BYTES)" \
		--output "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)"

selfhost-successor-portals: selfhost-successor-load-image
	@python3 tools/component-gen/target_successor_portals.py \
		--component-graph "$(SELFHOST_SUCCESSOR_COMPONENT_GRAPH)" \
		--successor-image "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)" \
		--output "$(SELFHOST_SUCCESSOR_PORTALS)"

selfhost-successor-verifier: selfhost-successor-portals
	@python3 tools/component-gen/target_successor_verifier.py \
		--successor-image "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)" \
		--portals "$(SELFHOST_SUCCESSOR_PORTALS)" \
		--successor-stack-arena-bytes "$(SELFHOST_SUCCESSOR_BPF_FRAME_BYTES)" \
		--max-call-depth "$(SELFHOST_SUCCESSOR_MAX_CALL_DEPTH)" \
		--max-steps "$(SELFHOST_SUCCESSOR_MAX_STEPS)" \
		--output "$(SELFHOST_SUCCESSOR_VERIFIER)"

selfhost-successor-executor: selfhost-successor-verifier
	@python3 tools/component-gen/target_successor_executor.py \
		--successor-image "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)" \
		--portals "$(SELFHOST_SUCCESSOR_PORTALS)" \
		--verifier "$(SELFHOST_SUCCESSOR_VERIFIER)" \
		--semantics "$(WHOLE_IMAGE_PAGE_SEMANTICS)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_CONTROL_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_ALU_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_ALU_EXTRA_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_SCALAR_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_INDIRECT_CONTROL_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_SYSTEM_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_VECTOR_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_EXECUTOR_SEMANTIC_EXTENSION)" \
		--semantic-extension "$(SELFHOST_SUCCESSOR_INLINE_SEMANTIC_EXTENSION)" \
		--clang-x86 /usr/bin/clang --objdump "$(WHOLE_IMAGE_OBJDUMP)" \
		--successor-stack-frame-bytes "$(SELFHOST_SUCCESSOR_BPF_FRAME_BYTES)" \
		--max-call-depth "$(SELFHOST_SUCCESSOR_MAX_CALL_DEPTH)" \
		--max-steps "$(SELFHOST_SUCCESSOR_MAX_STEPS)" \
		--output "$(SELFHOST_SUCCESSOR_EXECUTOR)"

selfhost-successor-immutable-ramfs:
	@./scripts/build-selfhost-successor-immutable-ramfs.sh \
		"$(SELFHOST_SUCCESSOR_RAMFS_INPUT)" \
		"$(SELFHOST_SUCCESSOR_BUSYBOX)" \
		"$(SELFHOST_SUCCESSOR_IMMUTABLE_RAMFS)"

selfhost-successor-component-inputs:
	@test -s "$(SELFHOST_SUCCESSOR_ENTRYPOINT_ROLE_CONTRACT)" || { echo "authenticated entrypoint role contract is required" >&2; exit 2; }
	@test -s "$(SELFHOST_SUCCESSOR_CONTINUATION_EDGE_CONTRACT)" || { echo "authenticated continuation edge contract is required" >&2; exit 2; }

selfhost-successor-role-unit:
	@test -n "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)" || { echo "SELFHOST_SUCCESSOR_ROLE_UNIT_DIR must name an authenticated component verifier unit" >&2; exit 2; }
	@python3 scripts/derive-successor-role-unit.py \
		--unit-directory "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)" \
		--output "$(SELFHOST_SUCCESSOR_ROLE_UNIT_INPUTS)"

selfhost-successor-role-requests: selfhost-successor-load-image selfhost-successor-role-unit
	@python3 scripts/derive-successor-role-requests.py \
		--unit-directory "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)" \
		--image-contract "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)/entrypoint-continuation-contract.json" \
		--image-manifest-sha256 "sha256:$$(sha256sum "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)/successor-load-image.manifest.json" | awk '{print $$1}')" \
		--output "$(SELFHOST_SUCCESSOR_ROLE_REQUESTS)"

ifeq ($(origin SELFHOST_SUCCESSOR_UPSTREAM_JIT_COMPILER),file)
selfhost-successor-role-artifacts: selfhost-successor-upstream-jit-compiler
endif
selfhost-successor-role-artifacts: selfhost-successor-role-requests
	@test -x "$(SELFHOST_SUCCESSOR_UPSTREAM_JIT_COMPILER)" || { echo "upstream JIT compiler is required" >&2; exit 2; }
	@python3 scripts/build-successor-role-artifacts.py \
		--role-requests "$(SELFHOST_SUCCESSOR_ROLE_REQUESTS)" \
		--compiler-kernel "$(SELFHOST_SUCCESSOR_COMPILER_OUT)" \
		--compiler "$(SELFHOST_SUCCESSOR_UPSTREAM_JIT_COMPILER)" \
		--output "$(SELFHOST_SUCCESSOR_ROLE_ARTIFACTS)"

selfhost-successor-role-program-set: selfhost-successor-load-image selfhost-successor-role-unit selfhost-successor-role-artifacts
	@test -s "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)/component-verifier-unit.manifest.json" || { echo "authenticated role unit manifest is required" >&2; exit 2; }
	@test -s "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)/component-verifier-unit.bpf.bin" || { echo "authenticated role unit program is required" >&2; exit 2; }
	@test -s "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)/upstream-jit-request.bin" || { echo "authenticated role request template is required" >&2; exit 2; }
	@test -s "$(SELFHOST_SUCCESSOR_ROLE_ARTIFACTS)/role-artifacts.json" || { echo "independently verified role artifact index is required" >&2; exit 2; }
	@python3 scripts/bind-successor-role-artifacts.py \
		--artifact-index "$(SELFHOST_SUCCESSOR_ROLE_ARTIFACTS)/role-artifacts.json" \
		--image-contract "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)/entrypoint-continuation-contract.json" \
		--unit-directory "$(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)" \
		--image-manifest "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)/successor-load-image.manifest.json" \
		--output "$(SELFHOST_SUCCESSOR_ROLE_PROGRAM_SET)"
	@test -s "$(SELFHOST_SUCCESSOR_ROLE_PROGRAM_SET)/entrypoint-program-set.json" || { echo "authenticated role set envelope is required" >&2; exit 2; }
	@test -s "$(SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET)" || { echo "authenticated entrypoint program set is required" >&2; exit 2; }
	@test -s "$(SELFHOST_SUCCESSOR_CONTINUATION_EDGES)" || { echo "authenticated continuation edges are required" >&2; exit 2; }

selfhost-successor-runtime: selfhost-successor-executor $(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)),selfhost-successor-role-program-set selfhost-successor-component-inputs) $(if $(strip $(SELFHOST_SUCCESSOR_WORKLOAD_ID)),selfhost-successor-immutable-ramfs)
	@python3 tools/component-gen/target_successor_runtime.py \
		--successor-image "$(SELFHOST_SUCCESSOR_LOAD_IMAGE)" \
		--portals "$(SELFHOST_SUCCESSOR_PORTALS)" \
		--verifier "$(SELFHOST_SUCCESSOR_VERIFIER)" \
		--executor "$(SELFHOST_SUCCESSOR_EXECUTOR)" \
		--kernel-out "$(SELFHOST_SUCCESSOR_OUT)" \
		$(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)),--entrypoint-program-set "$(SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET)") \
		$(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)),--continuation-edges "$(SELFHOST_SUCCESSOR_CONTINUATION_EDGES)") \
		$(if $(strip $(SELFHOST_SUCCESSOR_ROLE_UNIT_DIR)),--upstream-jit-artifact-set "$(SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET)") \
		--cpu-count 4 \
		--busybox "$(SELFHOST_SUCCESSOR_BUSYBOX)" $(if $(strip $(SELFHOST_SUCCESSOR_WORKLOAD_ID)),--immutable-ramfs "$(SELFHOST_SUCCESSOR_IMMUTABLE_RAMFS)" --workload-fixtures "$(SELFHOST_SUCCESSOR_WORKLOAD_FIXTURES)" --workload-id "$(SELFHOST_SUCCESSOR_WORKLOAD_ID)") \
		--output "$(SELFHOST_SUCCESSOR_RUNTIME)"

selfhost-successor-runtime-probe: selfhost-successor-runtime
	@python3 tests/target-source-closure/run_target_successor_runtime.py \
		"$(SELFHOST_SUCCESSOR_RUNTIME)"

selfhost-successor-donor-contract: selfhost-successor-runtime
	@python3 tools/component-gen/target_successor_donor_contract.py \
		--runtime "$(SELFHOST_SUCCESSOR_RUNTIME)" \
		--output "$(SELFHOST_SUCCESSOR_DONOR_CONTRACT)"

selfhost-successor-donor-loader: selfhost-successor-donor-contract
	@./scripts/build-selfhost-successor-donor-loader.sh \
		"$(SELFHOST_SUCCESSOR_DONOR_CONTRACT)" \
		"$(SELFHOST_SUCCESSOR_DONOR_LOADER)" "$(KERNEL)"

selfhost-successor-stage-image: selfhost-successor-donor-loader
	@SELFHOST_SUCCESSOR_RUNTIME="$(SELFHOST_SUCCESSOR_RUNTIME)" \
		SELFHOST_SUCCESSOR_DONOR_CONTRACT="$(SELFHOST_SUCCESSOR_DONOR_CONTRACT)" \
		SELFHOST_SUCCESSOR_DONOR_LOADER="$(SELFHOST_SUCCESSOR_DONOR_LOADER)" \
		TARGET_TINY_SEED_OUT="$(SELFHOST_DONOR_SEED_OUT)" JOBS="$(JOBS)" \
		./scripts/build-target-tiny.sh "$(KERNEL)" \
		"$(SELFHOST_DONOR_OUT)" "$(SELFHOST_DONOR_INITRAMFS)"

selfhost-successor-stage-kvm: selfhost-successor-stage-image
	@SELFHOST_SUCCESSOR_COMMIT="$(SELFHOST_SUCCESSOR_COMMIT)" \
		SELFHOST_SUCCESSOR_EXPECT_WORKLOAD="$(SELFHOST_SUCCESSOR_EXPECT_WORKLOAD)" \
		./scripts/run-selfhost-successor-stage-qemu.sh \
		"$(SELFHOST_DONOR_OUT)" "$(SELFHOST_DONOR_INITRAMFS)" \
		"$(SELFHOST_STAGE_RESULT)" "$(SELFHOST_SUCCESSOR_RUNTIME)" \
		"$(SELFHOST_SUCCESSOR_DONOR_CONTRACT)"

selfhost-successor-closure-check:
	@python3 tests/target-source-closure/test_target_source_closure.py
	@python3 tests/target-source-closure/test_allocation_attributes.py
	@python3 tests/atomic-source-lowering/test_atomic_source.py
	@python3 tests/test_source_pointer_storage.py
	@python3 tests/llvm-guarded-pointer-integer/test_guarded_pointer_integer.py
	@python3 tests/llvm-guarded-pointer-integer/test_successor_address_window.py
	@python3 tests/llvm-guarded-pointer-integer/test_arena_cast_dedupe.py
	@python3 tests/llvm-guarded-pointer-integer/test_arena_owned_pointer_returns.py
	@python3 tests/llvm-guarded-pointer-integer/test_arena_owned_return_binding.py
	@python3 tests/llvm-guarded-pointer-integer/test_canonical_loop_body_bases.py
	@python3 tests/llvm-guarded-pointer-integer/test_source_call_closure.py
	@python3 tests/llvm-guarded-pointer-integer/test_indirect_call_targets.py
	@python3 tests/llvm-guarded-pointer-integer/test_request_kernel_identity.py
	@python3 tests/llvm-guarded-pointer-integer/test_aggregate_pointer_transport.py
	@python3 tests/llvm-guarded-pointer-integer/test_severed_call_effects.py
	@python3 tests/llvm-guarded-pointer-integer/test_call_depth_partition_criterion.py
	@python3 tests/llvm-guarded-pointer-integer/test_droppable_call_condition.py
	@python3 tests/llvm-guarded-pointer-integer/test_projected_constant_observability.py
	@python3 tests/allocator-forwarding/test_forwarding.py
	@python3 tests/target-source-closure/test_kmalloc_sizes.py
	@python3 tests/target-source-closure/test_cache_percpu_state.py
	@python3 tests/target-source-closure/test_slab_geometry.py
	@python3 tests/target-source-closure/test_target_component_providers.py
	@python3 tests/target-upstream-jit-request/test_memset_semantic_boundaries.py
	@python3 tests/target-upstream-jit-request/test_arena_cast_dedupe_lowering.py
	@python3 tests/target-source-closure/test_target_koperation_providers.py
	@python3 tests/target-source-closure/test_target_successor_portals.py
	@python3 tests/target-source-closure/test_target_successor_verifier.py
	@python3 tests/target-source-closure/test_target_successor_executor.py
	@python3 tests/target-source-closure/test_target_successor_runtime.py
	@python3 tests/target-source-closure/test_target_successor_donor_contract.py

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
