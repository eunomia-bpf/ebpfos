# PERF uses the shared tree runner; these targets do not rebuild Source.
# MAKEFILES=$PWD/experiments/perf/attribution/perf.mk is read before tree.mk.
PERF_RUN ?= $(shell date -u +%Y%m%dT%H%M%SZ)
.PHONY: perf-real-applications
perf-real-applications:
	$(PYTHON) experiments/perf/attribution/applications.py --tree $(T) --run $(PERF_RUN) \
	 --applications /workspaces/store/apps/static --apps $(PERF_REAL_APP) --database postgres \
	 --pairs 10 --warmup 5 --duration 30 --redis-requests 1000000 --cpus 0-3 --pin-vcpus
.PHONY: perf-case1-config perf-case1-throughput
# Retained components and userspace binary; these targets perform no codegen.
perf-case1-config:
	$(PYTHON) experiments/case1-per-process-config/runner.py --tree $(T) \
	 --raw $(T)/raw/case1/$(PERF_RUN) --image $(or $(PERF_CASE1_IMAGE),native) \
	 --arms $(PERF_CASE1_ARM) --boots 7 \
	 --workload-binary $(T)/raw/case1/20261117/workload-maps.bin run
perf-case1-throughput:
	$(PYTHON) experiments/case1-per-process-config/throughput.py --tree $(T) \
	 --raw $(T)/raw/case1/$(PERF_RUN) --image $(or $(PERF_CASE1_IMAGE),native) \
	 --arms $(PERF_CASE1_ARM) --boots 3 --warm 10 --duration 30 run
.PHONY: perf-workload-tools perf-workload-products
perf-workload-tools:
	+$(MAKE) MAKEFILES= -j$(or $(JOBS),$(shell nproc)) -f $(CURDIR)/experiments/perf/attribution/perf.mk T=$(T) perf-workload-products
perf-workload-products: $(T)/inputs/workloads/syscall-bench $(T)/inputs/workloads/kv-server $(T)/inputs/workloads/bench-body
$(T)/inputs/workloads/syscall-bench: $(CURDIR)/experiments/perf/attribution/syscall-bench.c
	mkdir -p "$(dir $@)"
	clang-18 -static -O2 "$<" -o "$@"
$(T)/inputs/workloads/kv-server: $(CURDIR)/experiments/perf/attribution/kv-server.c
	mkdir -p "$(dir $@)"
	clang-18 -static -O2 -pthread "$<" -o "$@"
$(T)/inputs/workloads/bench-body: $(CURDIR)/experiments/perf/attribution/body.c
	mkdir -p "$(dir $@)"
	clang-18 -static -O2 "$<" -o "$@"
.PHONY: perf-dynamic-profile-report
perf-dynamic-profile-report:
	$(PYTHON) experiments/perf/attribution/compare.py --profile $(PERF_PROFILE_RAW) \
	 --out $(T)/raw/attribution/$(PERF_RUN)/report --callers --host-exposure
.PHONY: perf-case-switch-prepare perf-case-switch-run
.PHONY: perf-case-switch-discover
perf-case-switch-discover:
	$(PYTHON) -m tools.toolchain link-units --output $(T)/compiler/link-units
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --run $(PERF_RUN) \
	 --image $(or $(PERF_SWITCH_IMAGE),native) --switch-source $(or $(PERF_SWITCH_SOURCE),/mm/shmem.c) \
	 --witness-function $(or $(PERF_SWITCH_FUNCTION),shmem_file_splice_read) switch-discover
.PHONY: perf-case-switch-component
.PHONY: perf-case-file-switch-prepare perf-case-file-switch-run
.PHONY: perf-case-file-switch-observer
perf-case-file-switch-observer:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --run $(PERF_RUN) file-switch-observer
.PHONY: perf-case-switch-observer
perf-case-switch-observer:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --run $(PERF_RUN) switch-observer
perf-case-file-switch-prepare perf-case-file-switch-run:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --run $(PERF_RUN) \
	 --image $(or $(PERF_SWITCH_IMAGE),aot) --switch-package $(PERF_SWITCH_PACKAGE) \
	 --switch-observer $(PERF_SWITCH_OBSERVER) $(if $(PERF_SWITCH_PEER_SAMEFS),--switch-probe-peer-same-filesystem,) $(patsubst perf-case-%,%,$@)
.PHONY: perf-case-switch-operations
perf-case-switch-operations:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --run $(PERF_RUN) \
	 --switch-package $(PERF_SWITCH_PACKAGE) switch-operations
perf-case-switch-component:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --run $(PERF_RUN) \
	 --image $(or $(PERF_SWITCH_IMAGE),native) --switch-catalog $(PERF_SWITCH_CATALOG) switch-component
perf-case-switch-prepare perf-case-switch-run:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --run $(PERF_RUN) \
	 --image $(or $(PERF_SWITCH_IMAGE),aot) $(if $(PERF_SWITCH_PACKAGE),--switch-package $(PERF_SWITCH_PACKAGE),) \
	 $(if $(PERF_SWITCH_OBSERVER),--switch-observer $(PERF_SWITCH_OBSERVER),) \
	 $(if $(PERF_SWITCH_OBJECTS),--switch-objects,) $(if $(PERF_SWITCH_PROBE_FILE),--switch-probe-file $(PERF_SWITCH_PROBE_FILE),) $(if $(PERF_SWITCH_PEER_FILE),--switch-probe-peer-file $(PERF_SWITCH_PEER_FILE),) $(if $(PERF_SWITCH_PEER_SAMEFS),--switch-probe-peer-same-filesystem,) $(if $(PERF_SWITCH_PROCESS_TREE),--switch-process-tree,) --switch-application $(or $(PERF_SWITCH_APPLICATION),nginx) $(patsubst perf-case-%,%,$@)
.PHONY: perf-case-switch-original-control perf-case-switch-original-prepare
# Reuse the original-body witness producer. Prepare against the newly built
# image before the no-publication and publication controls; no source splice.
perf-case-switch-original-prepare:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) \
	 --run $(PERF_RUN)-package --image $(or $(PERF_SWITCH_IMAGE),aot) --jit-witness \
	 --witness-function $(or $(PERF_SWITCH_FUNCTION),shmem_file_splice_read) prepare
perf-case-switch-original-control: perf-case-switch-original-prepare
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) \
	 --run $(PERF_RUN)-control --image $(or $(PERF_SWITCH_IMAGE),aot) switch-run
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) \
	 --run $(PERF_RUN)-published --image $(or $(PERF_SWITCH_IMAGE),aot) \
	 --switch-package $(T)/inputs/usecases/application-execution-witness/package \
	 --switch-application nginx switch-run
.PHONY: perf-m10-verifier-object
# Compile only the changed translation unit in the one existing Kbuild tree;
# leave the installed base/image available to current measurement readers.
perf-m10-verifier-object:
	$(PYTHON) -m tools.aot.build --kernel-source $(T)/kernel --work $(T)/build \
	 --inputs $(T)/inputs --config $(T)/kernel.config --native-ir $(T)/inputs/linked-ir.bc \
	 --jobs $(JOBS) --object kernel/bpf/verifier.o
.PHONY: perf-m10-field-writers
PERF_FIELD_PASSES ?= function(mem2reg)
perf-m10-field-writers:
	$(PYTHON) -m tools.toolchain effect-field-writes --output $(T)/compiler/effect-field-writes
	@status=0; readers=; index=0; \
	 for source in $(PERF_FIELD_INPUTS); do \
	  output=$(T)/raw/attribution/$(PERF_RUN)/field-writers/$$index; mkdir -p $$output; \
	  printf '%s\n' "$$source" > $$output/input.txt; \
	  ( opt-18 '-passes=$(PERF_FIELD_PASSES)' $$source -o $$output/source.bc && \
	   $(T)/compiler/effect-field-writes \
	   --input=$$output/source.bc --btf=$(T)/inputs/native.vmlinux \
	   --table=$$output/writes.tsv --report=$$output/report.tsv \
	   --pointer-table=$$output/pointer-writes.tsv --nullability=$$output/nullability.tsv \
	   --field-hints=$$output/field-hints.tsv --writer-bounds=$$output/writer-bounds.tsv \
	   --writer-effects=$$output/writer-effects.tsv --argument-bounds=$$output/argument-bounds.tsv \
	   --return-layouts=$$output/return-layouts.tsv \
	   ) > $$output/stdout.txt 2> $$output/stderr.txt & readers="$$readers $$!"; \
	  index=$$((index+1)); \
	 done; \
	 for reader in $$readers; do wait $$reader || status=$$?; done; exit $$status
.PHONY: perf-m10-writer-controls
perf-m10-writer-controls:
	$(PYTHON) -m tools.toolchain effect-field-writes --output $(T)/compiler/effect-field-writes
	PYTHONPATH=$(CURDIR) $(PYTHON) -c "from tests.compiler.run_case import run; run('tools/componentizer/idioms/test_source_pointer_words.py', ['--tool', '$(T)/compiler/effect-field-writes', '--out', '$(T)/raw/attribution/$(PERF_RUN)/writer-controls'])"
.PHONY: perf-cpu-producer-controls
perf-cpu-producer-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -c "import subprocess; from tests.toolchain import build; subprocess.run([str(build('idioms/test_percpu_effects.cpp'))],check=True)"
.PHONY: perf-source-extract-controls
perf-source-extract-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tools/aot/test_rung.py::test_make_tree_sync_extraction_and_retained_native_inputs
.PHONY: perf-m10-image-field-writers
PERF_WRITER_MANIFEST ?= $(T)/inputs/link.json
perf-m10-image-field-writers:
	$(PYTHON) -m tools.toolchain effect-field-writes --output $(T)/compiler/effect-field-writes
	$(T)/compiler/effect-field-writes --native-source-manifest=$(PERF_WRITER_MANIFEST) \
	 --btf=$(T)/inputs/native.vmlinux --batch-output=$(T)/raw/attribution/$(PERF_RUN)/field-writers --jobs=$(JOBS)
.PHONY: perf-m10-object-input-test
.PHONY: perf-m10-source-address-atomics
perf-m10-source-address-atomics:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --runtime-tree=$(T) $(if $(filter 1,$(or $(PERF_SOURCE_BASELINE),$(PERF_ATOMIC_BASELINE),0)),--source-baseline) --kernel-image=$(T)/inputs/native.bzImage --guest-results=$(T)/raw/attribution/$(PERF_RUN)/source-address-atomics runtime/tests/test_native_call_kvm.py::test_source_address_atomics
.PHONY: perf-m10-native-source-stack
perf-m10-native-source-stack:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --runtime-tree=$(T) $(if $(filter 1,$(or $(PERF_SOURCE_BASELINE),0)),--source-baseline) --kernel-image=$(T)/inputs/native.bzImage --guest-results=$(T)/raw/attribution/$(PERF_RUN)/native-source-stack runtime/tests/test_native_call_kvm.py::test_native_source_stack
perf-m10-object-input-test:
	$(PYTHON) -m tools.toolchain btf-types.so --output $(T)/compiler/types.so
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tools/componentizer/whole_kernel/test_record_readers.py::test_record_readers
.PHONY: perf-m10-input-versions
PERF_SOURCE_ENTRIES ?= $(PERF_SOURCE_COMPONENT)/entries.json
PERF_INPUT_TRANSFORM ?= agent:native-object-inputs
PERF_INPUT_SCRIPT ?= experiments/perf/attribution/native-object-inputs.json
perf-m10-input-versions:
	$(PYTHON) -m tools.toolchain btf-types.so --output $(T)/compiler/types.so
	$(PYTHON) -m tools.toolchain bpf-codegen --output $(T)/compiler/bpf-codegen
	EBPFOS_TYPE_BTF=$(T)/inputs/native.vmlinux $(PYTHON) experiments/usecases/component-composition/version.py --tree $(T) $(foreach path,$(PERF_SOURCE_ENTRIES),--entries $(path)) $(foreach path,$(PERF_ORIGINAL_ENTRIES),--original-entries $(path)) --transform $(PERF_INPUT_TRANSFORM) --script $(PERF_INPUT_SCRIPT) --out $(T)/raw/attribution/$(PERF_RUN)/input-versions
.PHONY: perf-m10-native-inputs
perf-m10-native-inputs:
	$(PYTHON) -m tools.toolchain btf-types.so --output $(T)/compiler/types.so
	mkdir -p $(T)/raw/attribution/$(PERF_RUN)/native-inputs
	EBPFOS_TYPE_BTF=$(T)/inputs/native.vmlinux opt-18 -load-pass-plugin=$(T)/compiler/types.so -passes=ebpfos-btf-native-object-descriptions,verify $(PERF_INPUT_IR) -o $(T)/raw/attribution/$(PERF_RUN)/native-inputs/load.bc
	llvm-dis-18 $(T)/raw/attribution/$(PERF_RUN)/native-inputs/load.bc -o $(T)/raw/attribution/$(PERF_RUN)/native-inputs/load.ll
.PHONY: perf-m10-static-trampoline
perf-m10-static-trampoline: $(T)/inputs/exporter/image_export
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --runtime-tree=$(T) --kernel-image=$(T)/inputs/native.bzImage --guest-results=$(T)/raw/attribution/$(PERF_RUN) runtime/tests/test_native_call_kvm.py::test_variadic_static_trampoline_load
.PHONY: perf-m10-component-versions
perf-m10-component-versions:
	$(PYTHON) experiments/usecases/component-composition/versions.py --tree $(T) --holder $(PERF_HOLDER) --release $(PERF_RELEASE) --scope components-view --kernel $(T)/kernel $(if $(PERF_AGENT_SOURCE),--agent-source $(PERF_AGENT_SOURCE),) --out $(T)/raw/components/$(PERF_RUN)
.PHONY: perf-m10-source-scope
perf-m10-source-scope:
	$(PYTHON) -m tools.toolchain bpf-codegen --output $(T)/compiler/bpf-codegen
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tools/aot/test_census.py::test_boot_body_and_native_call_survive_packaging
.PHONY: perf-m10-source-reemit
PERF_ORIGINAL_COMPONENT ?= $(PERF_SOURCE_COMPONENT)
perf-m10-source-reemit:
	$(PYTHON) -m tools.aot.bind_koperations --entries $(PERF_SOURCE_COMPONENT)/entries.json --original-entries $(PERF_ORIGINAL_COMPONENT)/entries.json --bindings $(PERF_BINDINGS) --codegen $(T)/compiler/bpf-codegen --jobs $(JOBS) --output $(T)/raw/attribution/$(PERF_RUN)/source-scope/package
.PHONY: perf-m10-component-verify
# Reuse a prepared component and the normal-only image exporter on both bases.
# PERF_COMPONENT names the retained input, not a new source/build tree.
PERF_VERIFY_IMAGES ?= native aot
PERF_VERIFY_CPU_SECONDS ?= 1
PERF_VERIFY_MEMORY_MIB ?= 2048
PERF_VERIFY_LOAD_JOBS ?= 1
PERF_VERIFY_TIMEOUT_SECONDS ?= 120
perf-m10-component-verify: $(T)/inputs/exporter/image_export
	$(if $(PERF_PREPARED_FILES),:,$(PYTHON) -m tools.aot.prepare $(foreach source,$(or $(PERF_COMPONENTS),$(PERF_COMPONENT)),--source $(source)) --output $(T)/raw/attribution/$(PERF_RUN)/component-verify/inputs)
	@status=0; readers=; \
	 for image in $(PERF_VERIFY_IMAGES); do \
	  $(PYTHON) -m tools.aot.export --verify-only --load-cpu-seconds $(PERF_VERIFY_CPU_SECONDS) \
	   --files $(or $(PERF_PREPARED_FILES),$(T)/raw/attribution/$(PERF_RUN)/component-verify/inputs/files.json) \
	   --driver $(T)/inputs/exporter/image_export --kernel-image $(T)/inputs/$$image.bzImage \
	   --run $(T)/raw/attribution/$(PERF_RUN)/component-verify/$$image/guest \
	   --output $(T)/raw/attribution/$(PERF_RUN)/component-verify/$$image/verdict \
	   --native $(T)/inputs/native.o --objtool $(T)/build/tools/objtool/objtool \
	   --config $(T)/kernel.config --source-config $(T)/kernel.config \
	   --memory-mib $(PERF_VERIFY_MEMORY_MIB) --load-jobs $(PERF_VERIFY_LOAD_JOBS) --cpus 4 --timeout-seconds $(PERF_VERIFY_TIMEOUT_SECONDS) & \
	  readers="$$readers $$!"; \
	 done; \
	 for reader in $$readers; do wait $$reader || status=$$?; done; exit $$status
.PHONY: perf-m10-variadic-repro
perf-m10-variadic-repro:
	$(PYTHON) -m tools.toolchain btf-versions --output $(T)/compiler/btf-versions
	mkdir -p $(T)/raw/attribution/$(PERF_RUN)/variadic-repro
	llvm-dis-18 $(T)/raw/components/pair-four-loopadd-20261114/versions/drivers/image/base/drivers/block/loop.c/prepared/5/load.bc -o $(T)/raw/attribution/$(PERF_RUN)/variadic-repro/input.ll
	$(T)/compiler/bpf-codegen $(T)/raw/components/pair-four-loopadd-20261114/versions/drivers/image/base/drivers/block/loop.c/prepared/5/load.bc -o $(T)/raw/attribution/$(PERF_RUN)/variadic-repro/program.o
	$(T)/compiler/btf-versions --btf $(T)/raw/attribution/$(PERF_RUN)/variadic-repro/program.o --out $(T)/raw/attribution/$(PERF_RUN)/variadic-repro/functions.json
.PHONY: perf-pread-sampled-instructions
perf-pread-sampled-instructions:
	$(PYTHON) tools/aot/compare_bodies.py $(T)/inputs/native.vmlinux $(T)/inputs/aot.vmlinux $(T)/inputs/feature-bits.tsv --samples $(T)/raw/attribution/$(PERF_SAMPLE_RUN) --out $(T)/raw/attribution/$(PERF_RUN)/sampled-instructions
.PHONY: perf-pread-attribution
perf-pread-attribution:
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/native --image native --workload pread --cpus 0-3 --pin-vcpus
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/aot --image aot --workload pread --cpus 0-3 --pin-vcpus
.PHONY: perf-register-scheduling
perf-register-scheduling:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py --units $(T)/units --entries $(T)/inputs/usecases/specialization/specialized/package/entries.json --codegen $(T)/compiler/bpf-codegen --out $(T)/raw/attribution/$(PERF_RUN)/register-pressure --scheduler-variants
.PHONY: perf-symbolic-load-lifetimes
perf-symbolic-load-lifetimes:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py --mir-folder $(T)/raw/attribution/$(PERF_MIR_RUN)/register-pressure --out $(T)/raw/attribution/$(PERF_RUN)/symbolic-load-lifetimes
.PHONY: perf-toolchain-recovery
perf-toolchain-recovery:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tests/test_toolchain.py::test_ninja_rebuilds_only_after_a_change
.PHONY: perf-publication-gitlink
perf-publication-gitlink:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tools/eval/whole_image/test_owned_rows.py::OwnedRowTests::test_gitlink_updates_the_index_and_preserves_foreign_stage
.PHONY: perf-koperation-register-contract
.PHONY: perf-koperation-register-traffic
perf-koperation-register-traffic: perf-koperation-register-contract
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py --units $(T)/units --entries $(T)/inputs/usecases/specialization/specialized/package/entries.json --codegen $(T)/compiler/bpf-codegen --out $(T)/raw/attribution/$(PERF_RUN)/register-pressure --contract-btf $(T)/raw/koperation-register-contract/$(PERF_RUN)/compiler-operation-bindings/declared-register-contract.btf
perf-koperation-register-contract: $(T)/inputs/exporter/image_export
	$(PYTHON) -m tools.toolchain bpf-codegen --output $(T)/compiler/bpf-codegen
	$(PYTHON) -c 'import sys; from tools.kvm_guest import write_case_arguments; write_case_arguments(sys.argv[1], "tools/aot/test_bind_koperations.py", sys.argv[2:])' \
	  $(T)/raw/koperation-register-contract/$(PERF_RUN)/guest-config.json \
	  --codegen $(T)/compiler/bpf-codegen --export-driver $(T)/inputs/exporter/image_export \
	  --census-compiler $(T)/compiler/census-unit --pahole $(T)/pahole \
	  $(if $(KOP_BINDING_PREPARE_ONLY),--prepare-only) \
	  $(if $(KOP_PURE_COUNT_CONTROL),--count-control '$(subst ','"'"',$(KOP_PURE_COUNT_CONTROL))')
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --kernel-image=$(T)/inputs/native.bzImage --guest-results=$(T)/raw/koperation-register-contract/$(PERF_RUN) --guest-config=$(T)/raw/koperation-register-contract/$(PERF_RUN)/guest-config.json tools/aot/test_bind_koperations.py::test_rebound_operation_exports_and_executes
.PHONY: perf-realtime-trace-report
PERF_TRACE_REPORT_ARMS ?= 00-native 00-aot
PERF_TRACE_REPORT_NAME ?= latency-context-deadline.json
PERF_TRACE_REPORT_PHASE ?= trace-report
perf-realtime-trace-report:
	@status=0; readers=; \
	 for arm in $(PERF_TRACE_REPORT_ARMS); do \
	  taskset -c 4-23 $(PYTHON) experiments/perf/realtime/run.py --tree $(T) --run $(PERF_RUN) \
	   --report-input $(T)/raw/realtime/$(PERF_RUN)/$$arm \
	   --report-output $(T)/raw/realtime/$(PERF_RUN)/$$arm/$(PERF_TRACE_REPORT_NAME) $(PERF_TRACE_REPORT_PHASE) \
	   > $(T)/raw/realtime/$(PERF_RUN)/$$arm/$(PERF_TRACE_REPORT_NAME).stdout & readers="$$readers $$!"; \
	 done; \
	 for reader in $$readers; do wait $$reader || status=$$?; done; exit $$status
.PHONY: perf-koperation-rebinding
perf-koperation-rebinding:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --runtime-tree=$(T) --kernel-image=$(T)/inputs/native.bzImage --guest-results=$(T)/raw/koperation-rebinding/$(PERF_RUN) runtime/tests/test_image_tiers_kvm.py::test_koperation_names_relocate_against_each_running_image
.PHONY: perf-image-load-continuation
perf-image-load-continuation:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --runtime-tree=$(T) --kernel-image=$(T)/inputs/native.bzImage --guest-results=$(T)/raw/image-load-continuation/$(PERF_RUN) runtime/tests/test_image_tiers_kvm.py::test_failed_object_does_not_abort_later_loads
.PHONY: perf-constant-pool-control
perf-constant-pool-control:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) tools/aot/test_export.py::test_census_root_absent_from_native_still_enters_the_image
.PHONY: perf-retained-base-controls perf-retained-base-image
# The installed Native base remains valid after a failed AOT link. Reuse it
# explicitly while repairing that link in the one shared build directory.
perf-retained-base-controls:
	$(MAKE) MAKEFILES= -f tools/aot/tree.mk T=$(T) RUNG=$(RUNG) JOBS=$(JOBS) -o native verified-source-controls
perf-retained-base-image:
	$(MAKE) MAKEFILES= -f tools/aot/tree.mk T=$(T) RUNG=$(RUNG) JOBS=$(JOBS) -o native aot
.PHONY: perf-compiler-units
# Refresh the sole canonical units while a reader retains prepared/image
# objects. Image preparation/linking runs after that reader completes.
perf-compiler-units: tools
	$(MAKE) -f tools/aot/units.mk T=$(T) JOBS=$(JOBS) -j$(JOBS) all
.PHONY: perf-realtime-tools
perf-realtime-tools:
	$(PYTHON) experiments/usecases/component-composition/applications.py --sources /workspaces/store/apps --output /workspaces/store/apps/static --jobs $(JOBS) --only cyclictest,stress-ng
.PHONY: perf-realtime-pilot perf-realtime-contention-pilot perf-realtime-tools-pilot perf-realtime-integrity-pilot perf-realtime-ros2-pilot perf-realtime-ros2-load-pilot perf-realtime-ros2-pairs perf-realtime-ros2-pairs-report perf-realtime-pairs perf-realtime-attribute perf-realtime-trace
perf-realtime-pilot perf-realtime-contention-pilot perf-realtime-tools-pilot perf-realtime-integrity-pilot perf-realtime-ros2-pilot perf-realtime-ros2-load-pilot perf-realtime-ros2-pairs perf-realtime-ros2-pairs-report perf-realtime-pairs perf-realtime-attribute perf-realtime-trace:
	$(PYTHON) experiments/perf/realtime/run.py --tree $(T) --run $(PERF_RUN) $(if $(PERF_REALTIME_PILOT_IMAGE),--pilot-image $(PERF_REALTIME_PILOT_IMAGE),) $(if $(PERF_REALTIME_PILOT_SAMPLE),--pilot-sample,) $(if $(PERF_HOST_SCHEDULER_TRACE),--host-scheduler-trace,) $(if $(PERF_PILOT_EVENT_TRACE),--pilot-event-trace,) $(patsubst perf-realtime-%,%,$@)
.PHONY: perf-address-candidates perf-pairs perf-bodies
perf-address-candidates:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/addressing.py --objects $(T)/units --out $(T)/raw/attribution/$(PERF_RUN)/address-candidates
perf-bodies:
	$(PYTHON) tools/aot/compare_bodies.py $(T)/inputs/native.vmlinux $(T)/inputs/aot.vmlinux $(T)/inputs/feature-bits.tsv --manifest $(T)/inputs/export/bound-manifest.json --out $(T)/raw/attribution/$(PERF_RUN)/bodies
perf-pairs:
	$(PYTHON) experiments/perf/attribution/pairs.py --tree $(T) --run $(PERF_RUN)-fork --pairs 10 --cpus 0-3 $(if $(PERF_PIN_VCPUS),--pin-vcpus,)
	$(PYTHON) experiments/perf/attribution/syscalls.py --tree $(T) --run $(PERF_RUN)-syscalls --cycles 10 --cpus 0-3 $(if $(PERF_PREPARED_TOOLS),--prepared-tools,) $(if $(PERF_PIN_VCPUS),--pin-vcpus,)

.PHONY: perf-paired-contention
perf-paired-contention:
	$(PYTHON) -m runtime.measure.host_contention --cohort $(T)/raw/attribution/$(PERF_RUN)-fork --cohort $(T)/raw/attribution/$(PERF_RUN)-syscalls --output $(T)/raw/attribution/$(PERF_RUN)/paired-contention.csv

# Untimed metadata capture before the first restored-image pair. This writes
# observations only, without a kernel/unit build or an admission decision.
.PHONY: perf-image-symbols
perf-image-symbols:
	$(PYTHON) -c "from pathlib import Path; from experiments.perf.attribution.run import record_inputs; record_inputs(Path('$(T)'), Path('$(T)/raw/attribution/$(PERF_RUN)/image-symbols'), 'host-only metadata')"
	@status=0; readers=; \
	 for image in native aot; do \
	  llvm-readelf-18 --symbols --wide $(T)/inputs/$$image.vmlinux > $(T)/raw/attribution/$(PERF_RUN)/image-symbols/$$image.symtab.txt & readers="$$readers $$!"; \
	 done; \
	 for reader in $$readers; do wait $$reader || status=$$?; done; exit $$status

# Diagnostic profiles only; these targets have no compiler/unit/image prerequisite.
.PHONY: perf-dynamic-profile perf-profile-controls perf-profile-pilot perf-dynamic-compare
perf-dynamic-profile:
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/$(PERF_PROFILE_IMAGE) --image $(PERF_PROFILE_IMAGE) --workload $(PERF_PROFILE_WORKLOAD) --profile-seconds $(or $(PERF_PROFILE_SECONDS),2400) --samples 30000 --interval 0.1 --delay 0 --timeout 10800 --pin-vcpus --cpus 0-3 --callers $(if $(PERF_PREPARED_TOOLS),--prepared-tools,) $(if $(PERF_PROFILE_PAGES),--fork-mapped-pages $(PERF_PROFILE_PAGES),)

perf-profile-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q runtime/tests/test_kvm_guest.py::GuestLifecycle::test_cleanup_signals_guest_group

.PHONY: perf-live-resume-controls
perf-live-resume-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tools/eval/test_measure.py::Measurement::test_a_piece_that_lost_a_target_is_the_only_one_halved

perf-dynamic-compare:
	$(PYTHON) experiments/perf/attribution/compare.py --native $(T)/raw/attribution/$(PERF_RUN)/native --aot $(T)/raw/attribution/$(PERF_RUN)/aot --out $(T)/raw/attribution/$(PERF_RUN)/comparison --callers

perf-profile-pilot:
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/aot --image aot --workload $(or $(PERF_PROFILE_WORKLOAD),file-stat) --profile-seconds 2 --count 32 --samples 80 --interval 0.05 --delay 0 --timeout 120 --pin-vcpus --cpus 0-3 --callers $(if $(PERF_PROFILE_PAGES),--fork-mapped-pages $(PERF_PROFILE_PAGES),) $(if $(PERF_RESUME),--resume,)

.PHONY: perf-syscall-contention-control
perf-syscall-contention-control:
	$(PYTHON) experiments/perf/attribution/syscalls.py --tree $(T) --run $(PERF_RUN)-syscalls --cycles 1 --cpus 0-3 --pin-vcpus

.PHONY: perf-register-pressure
perf-register-pressure: tools
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py --units $(T)/units --entries $(T)/inputs/usecases/specialization/specialized/package/entries.json --codegen $(T)/compiler/bpf-codegen --out $(T)/raw/attribution/$(PERF_RUN)/register-pressure $(if $(PERF_ALLOCATION_VARIANTS),--allocator-variants,) $(if $(PERF_ALLOCATION_ALGORITHMS),--allocation-algorithms,) $(if $(PERF_DIVISION_VARIANTS),--division-variants,) $(if $(PERF_UNIT_BATCH),--pressure-cohort $(PERF_UNIT_BATCH),)

.PHONY: perf-integer-div-kvm
perf-integer-div-kvm: tools
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --guest-config=experiments/perf/attribution/input-integer-div.json --guest-results=$(T)/raw/attribution/$(PERF_RUN)/integer-div tools/componentizer/whole_kernel/test_bit_count_guest.py::test_bit_counts_guest

# CORE supplies application binaries in the shared guest base; no build here.
PERF_DATABASE ?= postgres
PERF_APPLICATIONS ?=
.PHONY: perf-applications
perf-applications:
	$(PYTHON) experiments/perf/attribution/applications.py --tree $(T) --run $(PERF_RUN)-applications --pairs 10 --cpus 0-3 --database $(PERF_DATABASE) $(if $(PERF_APPLICATIONS),--applications $(PERF_APPLICATIONS),) $(if $(PERF_PIN_VCPUS),--pin-vcpus,) $(if $(PERF_RESUME),--resume,)

# QMP samples start at the real timed wrk phase; these are attribution, not Q5 timing.
.PHONY: perf-nginx-attribution
perf-nginx-attribution:
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/native --image native --workload nginx --applications $(PERF_APPLICATIONS) --count 120 --samples 600 --interval 0.1 --delay 0 --cpus 0-3 $(if $(PERF_RESUME),--resume,)
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/aot --image aot --workload nginx --applications $(PERF_APPLICATIONS) --count 120 --samples 600 --interval 0.1 --delay 0 --cpus 0-3 $(if $(PERF_RESUME),--resume,)

.PHONY: perf-pause-controls
perf-pause-controls: tools
	$(PYTHON) experiments/perf/attribution/pause.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/pause-controls $(if $(PERF_PAUSE_UNIT),--unit $(PERF_PAUSE_UNIT),)

.PHONY: perf-unit-control
perf-unit-control: tools
	test -n "$(PERF_UNIT)"
	$(PYTHON) -m tools.aot.lower_unit --compiler $(T)/compiler --native $(T)/inputs/native.vmlinux --source $(T)/src/$(PERF_UNIT).bc --unit $(T)/units/$(PERF_UNIT)

# USECASE-authorized observation of the real Q2 co-run; timing is diagnostic.
.PHONY: perf-case-profile
perf-case-profile:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --applications $(PERF_APPLICATIONS) --case q2 --image native --cpu host --run $(PERF_RUN)-q2-native --records 2000000 --operations 2000000 --duration 60 --profile-kernel measure

# Untimed observation on installed inputs; rebuilding the base would invalidate
# the application window this diagnostic is intended to observe.
PERF_WITNESS_FUNCTION ?= filemap_fault
PERF_CASE_WITNESS = $(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --case q3 --image native --cpu host --run $(PERF_RUN)-original-body --records 4096 --operations 4096 --duration 2 --jit-witness --witness-function $(PERF_WITNESS_FUNCTION)
.PHONY: perf-case-witness
perf-case-witness:
	$(PERF_CASE_WITNESS) prepare
	$(PERF_CASE_WITNESS) witness

.PHONY: perf-driver-net-baseline
perf-driver-net-baseline:
	$(PYTHON) experiments/perf/driver-upgrade/network.py --tree $(T) --applications $(PERF_APPLICATIONS) --run $(PERF_RUN) --image $(or $(CS2_IMAGE),aot) --seconds $(or $(CS2_SECONDS),30) $(if $(CS2_CPU),--cpu $(CS2_CPU),)

.PHONY: perf-feature-controls
perf-feature-controls: tools
	PYTHONPATH=$(CURDIR) $(PYTHON) -c "from tests.compiler.run_case import configured; configured('tools/componentizer/sections/test.py')"
	PYTHONPATH=$(CURDIR) $(PYTHON) -c "from tests.compiler.run_case import configured; configured('tools/componentizer/sections/test_alternative.py')"

.PHONY: perf-address-model-controls
perf-address-model-controls: tools
	PYTHONUSERBASE=/workspaces/.agent-state/python PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tools/aot/test_census.py -k test_source_pic_setting_survives_aot_packaging

.PHONY: perf-address-model-export
perf-address-model-export: native tools $(T)/inputs/exporter/image_export
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/addressing.py --model-controls $(T) --out $(T)/raw/attribution/$(PERF_RUN)/address-models

.PHONY: perf-address-load-controls
perf-address-load-controls:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/addressing.py --model-controls $(T) --load-controls --out $(T)/raw/attribution/$(PERF_RUN)/address-loads

# Observe the failed candidate with early console and stopped CPU registers.
# The shared guest runner prepares its initramfs; the image is read in place.
PERF_BOOT_IMAGE ?= $(T)/raw/aot-candidate/aot.bzImage
.PHONY: perf-boot-diagnostic
perf-boot-diagnostic:
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/boot --image aot --kernel-image $(PERF_BOOT_IMAGE) --boot-diagnostic --timeout 60

.PHONY: perf-postgres-base
perf-postgres-base:
	$(PYTHON) experiments/usecases/component-composition/applications.py --sources /workspaces/store/apps --output /workspaces/store/apps/static --jobs $(JOBS) --only postgres

# Resolve/download through APT's own signed repository handling. No host install,
# kernel build or second guest base; package extraction is a later shared-base step.
ROS_APT := /workspaces/store/apps/ros2-apt
ROS_APT_OPTIONS = -o Dir::Etc::sourcelist=$(CURDIR)/experiments/perf/realtime/ros2.sources -o Dir::State::lists=$(ROS_APT)/lists -o Dir::Cache::archives=$(ROS_APT)/archives
$(ROS_APT)/ros-archive-keyring.gpg:
	mkdir -p $(ROS_APT)
	curl -fsSL -o $(ROS_APT)/ros.key https://raw.githubusercontent.com/ros/rosdistro/master/ros.key
	gpg --batch --dearmor --output $@ $(ROS_APT)/ros.key
.PHONY: perf-ros2-downloads
perf-ros2-downloads: $(ROS_APT)/ros-archive-keyring.gpg
	mkdir -p $(ROS_APT)/lists/partial $(ROS_APT)/archives/partial
	apt-get $(ROS_APT_OPTIONS) update
	apt-get $(ROS_APT_OPTIONS) --download-only --no-install-recommends -y install ros-kilted-controller-manager ros-kilted-ros2-control ros-kilted-ros2-controllers ros-kilted-robot-state-publisher
.PHONY: perf-ros2-stage
perf-ros2-stage:
	find $(ROS_APT)/archives -maxdepth 1 -name '*.deb' -print0 | xargs -0 -n1 -P$(JOBS) sh -c 'dpkg-deb -x "$$1" /workspaces/store/apps/static' sh

.PHONY: perf-process-rule-control
.PHONY: perf-operation-storage-control
perf-operation-storage-control:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q runtime/tests/test_component_version.py::test_cgroup_targets_keep_each_programs_actual_provider
perf-process-rule-control:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --runtime-tree=$(T) --kernel-image=$(T)/inputs/native.bzImage --guest-results=$(T)/raw/attribution/$(PERF_RUN)/process-rule runtime/tests/test_kernel_rule_kvm.py::test_process_scope_program

.PHONY: perf-cpu-coordinate-controls
perf-cpu-coordinate-controls:
	$(PYTHON) -m tools.toolchain test-idioms-test_percpu_effects --output $(T)/compiler/test-percpu-effects
	$(T)/compiler/test-percpu-effects

.PHONY: perf-cpu-coordinate-kvm
perf-cpu-coordinate-kvm:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --guest-config=$(PERF_CPU_CONFIG) --guest-results=$(T)/raw/attribution/$(PERF_RUN)/cpu-coordinate tools/componentizer/tests/percpu/test_guest.py::test_guest

.PHONY: perf-stack-traffic
perf-stack-traffic:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py $(T)/inputs/native.vmlinux $(T)/inputs/aot.vmlinux --out $(T)/raw/attribution/$(PERF_RUN)/stack-traffic

.PHONY: perf-call-boundaries
perf-call-boundaries:
	PYTHONPATH=$(CURDIR) $(PYTHON) -c "from pathlib import Path; from experiments.perf.attribution.run import record_inputs; record_inputs(Path('$(T)'), Path('$(T)/raw/attribution/$(PERF_RUN)/call-boundaries'), 'host-only inspection')"
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py $(T)/inputs/native.vmlinux $(T)/inputs/aot.vmlinux --pressure-cohort $(PERF_UNIT_BATCH) --retain-call-ir --out $(T)/raw/attribution/$(PERF_RUN)/call-boundaries

.PHONY: perf-unit-batch-control perf-object-before perf-object-after
perf-unit-batch-control: tools
	$(PYTHON) -m tools.aot.lower_unit --compiler $(T)/compiler --native $(T)/inputs/native.vmlinux --batch $(PERF_UNIT_BATCH) --jobs $(JOBS)
perf-object-before perf-object-after:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py --object-cohort $(PERF_UNIT_BATCH) --out $(T)/raw/attribution/$(PERF_RUN)/objects-$(patsubst perf-object-%,%,$@)

# Current compiler only; the same established four-field call/spill oracle.
.PHONY: perf-stack-slot-kvm
perf-stack-slot-kvm:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --guest-config=$(PERF_STACK_CONFIG) --guest-results=$(T)/raw/attribution/$(PERF_RUN)/stack-slots tools/componentizer/whole_kernel/test_native_call_clobber_guest.py::test_native_call_clobber_guest

.PHONY: perf-symbolic-hint-cohort
perf-symbolic-hint-cohort: tools
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py --units $(T)/units --entries $(T)/inputs/usecases/specialization/specialized/package/entries.json --pressure-cohort $(PERF_UNIT_BATCH) --symbolic-hints --codegen $(T)/compiler/bpf-codegen --out $(T)/raw/attribution/$(PERF_RUN)/register-pressure

.PHONY: perf-symbolic-load-kvm
perf-symbolic-load-kvm:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/addressing.py --model-controls $(T) --load-controls --llvm-option=--bpf-symbolic-load-hints=true --out $(T)/raw/attribution/$(PERF_RUN)/symbolic-loads

.PHONY: perf-symbolic-real-bodies
perf-symbolic-real-bodies:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/addressing.py --hint-body-controls $(T) --hint-pairs $(PERF_HINT_PAIRS) --out $(T)/raw/attribution/$(PERF_RUN)/real-bodies

.PHONY: perf-division-real-bodies
perf-division-real-bodies:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/addressing.py --hint-body-controls $(T) --division-comparison $(T)/raw/attribution/$(PERF_RUN)/register-pressure/pressure.csv --out $(T)/raw/attribution/$(PERF_RUN)/division-real-bodies

.PHONY: perf-compiler-subset-boot
.PHONY: perf-compiler-subset-lower
perf-compiler-subset-lower: tools
	mkdir -p $(T)/raw/attribution/$(PERF_RUN)
	$(PYTHON) -m tools.aot.lower_unit --compiler $(T)/compiler --native $(T)/inputs/native.vmlinux --batch $(PERF_UNIT_BATCH) --jobs $(JOBS) > $(T)/raw/attribution/$(PERF_RUN)/lowering.json
	$(PYTHON) -m tools.aot.lower_unit --native $(T)/inputs/native.vmlinux --collect $(T)/units --sources $(T)/src
perf-compiler-subset-boot:
	$(PYTHON) experiments/edit-loop/boot_bisect.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/subset-boot --cohort $(PERF_UNIT_BATCH) --jobs $(JOBS)

.PHONY: perf-compiler-subset-resume
perf-compiler-subset-resume:
	$(PYTHON) experiments/edit-loop/boot_bisect.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/subset-boot --exported-subset $(PERF_SUBSET_EXPORT) --jobs $(JOBS)

.PHONY: perf-compiler-full-smoke
perf-compiler-full-smoke:
	$(PYTHON) experiments/edit-loop/boot_bisect.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/full-smoke --smoke-only --jobs $(JOBS)
