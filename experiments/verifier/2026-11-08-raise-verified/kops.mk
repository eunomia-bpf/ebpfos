# KOPS uses the shared tree runner and existing inventory/census/control modules.
# Load this experiment's targets with MAKEFILES; no separate build tree.
KOPS_CONFIG := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))kops/config.json
.PHONY: kops-case5-summary
.PHONY: kops-case5-graph
kops-case5-graph:
	mkdir -p $(RAW)/case5-graph-$(KOPS_RUN)
	$(PYTHON) -m experiments.case5-verified-view.paths --scan-only \
	  --vmlinux $(T)/inputs/native.vmlinux \
	  --root ovl_read_iter --root ovl_write_iter --root ovl_fsync --root ovl_mmap \
	  --root ovl_lookup --root ovl_permission \
	  --root ovl_copy_up --root ovl_copy_up_flags --root ovl_copy_up_start \
	  --out $(RAW)/case5-graph-$(KOPS_RUN)/paths
kops-case5-summary:
	$(PYTHON) -m experiments.case5-verified-view.paths \
	  --table experiments/case5-verified-view/read-write-fsync.csv \
	  --table experiments/case5-verified-view/copy-up.csv \
	  --table experiments/case5-verified-view/lookup-permission.csv \
	  --table experiments/case5-verified-view/all-paths.csv \
	  $(if $(KOPS_CASE5_PUBLISHED),--published-verification $(KOPS_CASE5_PUBLISHED)) \
	  $(if $(KOPS_CASE5_SOURCES),--source-definitions $(KOPS_CASE5_SOURCES)) \
	  --summary-out $(RAW)/case5-retained-paths-$(KOPS_RUN)/summary.json
# The experiment already records its inventory and baseline. Explicit job
# overrides remain available; a missing override uses those recorded inputs.
KOPS_INVENTORY ?= $(T)/$(shell $(PYTHON) -c 'import json,sys; print(json.load(open(sys.argv[1]))["inventory"])' $(KOPS_CONFIG))
KOPS_FORMAL_PATCHES = $(shell $(PYTHON) -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["current_source_proofs"]["formal_source_patches"]))' $(KOPS_CONFIG))
KOPS_BASELINE ?= $(T)/$(shell $(PYTHON) -c 'import json,sys; print(json.load(open(sys.argv[1]))["baseline"])' $(KOPS_CONFIG))
.PHONY: kops-ranking kops-controls kops-subset kops-host-controls
kops-ranking:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m tools.eval.refusals --tree $(T) \
	  --inline-mc-report $(KOPS_INVENTORY) --census $(KOPS_BASELINE) \
	  --out $(RAW)/kops-ranking-$(KOPS_RUN)
KOPS_HOST_TESTS ?= tools/eval/test_measure.py::Measurement::test_original_definitions_exclude_aliases_and_generated_helpers
kops-host-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  $(KOPS_HOST_TESTS)
.PHONY: kops-native-metadata-controls
kops-native-metadata-controls:
	set -e; fixture_binary=$$($(PYTHON) -m tools.toolchain test-native_set-test_finalize_btf); \
	  "$$fixture_binary"
.PHONY: kops-report-csv-controls
kops-report-csv-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --report-csv-rows $(KOPS_REPORT_CSV_ROWS) --report-csv-batch $(KOPS_REPORT_CSV_BATCH) \
	  --output $(RAW)/report-csv-$(KOPS_RUN)
.PHONY: kops-retained-csv-controls kops-retained-l8-csv kops-retained-l8b-csv
# Reuse retained guest observations; these extractors never launch a guest.
kops-retained-csv-controls:
	$(MAKE) -f tools/aot/tree.mk MAKEFILES=$(abspath experiments/verifier/2026-11-08-raise-verified/kops.mk) \
	  -j$(JOBS) kops-retained-l8-csv kops-retained-l8b-csv
kops-retained-l8-csv:
	mkdir -p $(RAW)/retained-csv-$(KOPS_RUN)
	PYTHONPATH=$(CURDIR) $(PYTHON) -m tools.eval.ptview --inputs $(T)/inputs \
	  --raw $(T)/raw/environment-cleanup-20261119/ptview-l8/kvm-10 \
	  --csv $(RAW)/retained-csv-$(KOPS_RUN)/l8.csv --extract-only
	cmp $(RAW)/retained-csv-$(KOPS_RUN)/l8.csv $(T)/raw/environment-receipts-20261119/l8-rederived.csv
kops-retained-l8b-csv:
	mkdir -p $(RAW)/retained-csv-$(KOPS_RUN)
	PYTHONPATH=$(CURDIR) $(PYTHON) -m tools.eval.ptview_pcid --inputs $(T)/inputs \
	  --raw $(T)/raw/environment-cleanup-20261119/ptview-l8-pcid/kvm-on-11 --pti on \
	  --csv $(RAW)/retained-csv-$(KOPS_RUN)/l8b.csv --extract-only
	cmp $(RAW)/retained-csv-$(KOPS_RUN)/l8b.csv $(T)/raw/environment-receipts-20261119/l8-pcid-rederived.csv
.PHONY: kops-unreachable-exit-controls
kops-unreachable-exit-controls:
	mkdir -p $(RAW)/kops-unreachable-exit-controls-$(KOPS_RUN)
	set -e; fixture_binary=$$($(PYTHON) -m tools.toolchain test-native_set-test_compiler_imports); \
	  "$$fixture_binary" $(RAW)/kops-unreachable-exit-controls-$(KOPS_RUN)/contracts.btf \
	  > $(RAW)/kops-unreachable-exit-controls-$(KOPS_RUN)/controls.txt
.PHONY: kops-source-abi-inventory
# Exercise the product's full caller context without emitting Source bitcode
# or starting a guest. Its existing projection diagnostics remain raw evidence.
kops-source-abi-inventory:
	mkdir -p $(RAW)/kops-source-abi-inventory-$(KOPS_RUN)
	$(C)/units --input $(T)/inputs/linked-ir.bc --native-pointer-results --inventory \
	  --jobs $(JOBS) --out $(RAW)/kops-source-abi-inventory-$(KOPS_RUN) \
	  > $(RAW)/kops-source-abi-inventory-$(KOPS_RUN)/inventory.txt \
	  2> $(RAW)/kops-source-abi-inventory-$(KOPS_RUN)/projections.txt
.PHONY: kops-diagnostic-controls
kops-diagnostic-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/aot/test_export.py::test_census_root_absent_from_native_still_enters_the_image
kops-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --output $(RAW)/kops-controls-$(KOPS_RUN)
kops-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  $(if $(KOPS_REPREPARE),--assembly-reprepare,) --output $(RAW)/kops-subset-$(KOPS_RUN)

.PHONY: kops-definition-subset
kops-definition-subset: $(if $(KOPS_COLLECT_ONLY)$(KOPS_COLLECT_CENSUSES),,$(T)/inputs/exporter/image_export) $(if $(KOPS_REPREPARE),$(T)/inputs/native.btf $(T)/raw/bindings.log,)
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py --tree $(T) \
	  --assembly-group $(KOPS_OPERATION_INPUTS) $(if $(KOPS_NATIVE_FAMILY),--assembly-native-family $(KOPS_NATIVE_FAMILY)) \
	  $(if $(KOPS_ERROR_CLASS),--assembly-error-class $(KOPS_ERROR_CLASS)) \
	  $(if $(KOPS_RETAINED_MISSING),--assembly-retained-missing) \
	  $(if $(KOPS_COLLECT_CENSUSES),--assembly-collect-censuses $(KOPS_COLLECT_CENSUSES)) \
	  --baseline $(KOPS_COMPARE_BASELINE) $(if $(KOPS_DIAGNOSTIC),--assembly-diagnostic "$(KOPS_DIAGNOSTIC)") \
	  $(if $(KOPS_REPREPARE),--assembly-reprepare) \
	  $(if $(KOPS_COLLECT_ONLY),--assembly-collect-only) \
	  $(if $(KOPS_BASELINE_COHORT),--assembly-baseline-cohort) \
	  --assembly-prepared $(T)/inputs/prepared/export --assembly-memory-mib $(or $(KOPS_MEMORY_MIB),2048) \
	  --assembly-load-jobs $(or $(KOPS_LOAD_JOBS),2) \
	  --assembly-batch-size $(or $(KOPS_BATCH_SIZE),512) \
	  --assembly-load-cpu-seconds $(or $(KOPS_LOAD_CPU_SECONDS),60) \
	  --assembly-timeout-seconds $(or $(KOPS_TIMEOUT_SECONDS),1200) \
	  --output $(RAW)/kops-definition-subset-$(KOPS_RUN)

.PHONY: kops-proof-objects
# Focused Kbuild confirmation uses the existing build and its Native flags.
KOPS_KERNEL_OBJECTS ?= kernel/bpf/verifier.o kernel/bpf/liveness.o kernel/bpf/backtrack.o kernel/ebpfos/koperation.o \
  kernel/ebpfos/rdmsr.o kernel/ebpfos/wrmsr.o \
  kernel/ebpfos/fault_loads.o kernel/ebpfos/fault_stores.o kernel/ebpfos/fault_movzx.o kernel/ebpfos/buffer_mov.o \
  kernel/ebpfos/percpu_arithmetic.o kernel/ebpfos/percpu_xadd.o \
  kernel/ebpfos/percpu_cmpxchg.o kernel/ebpfos/percpu_stores.o
kops-proof-objects:
	$(MAKE) -C $(T)/kernel O=$(T)/build LLVM=-18 -j$(JOBS) \
	  KCFLAGS="$$(cat $(T)/inputs/native-kcflags.txt)" \
	  $(KOPS_KERNEL_OBJECTS)
.PHONY: kops-native-boot
# The coordinator's November20 09:00 cut precedes the explicit native step.
# This target only boots that existing artifact through the shared launcher.
kops-native-boot:
	$(PYTHON) -m tools.kvm_guest --config experiments/unapproved-checks/config.json \
	  --image $(IN)/native.bzImage --work $(OUT)/native-boot/staging \
	  --out $(OUT)/native-boot --memory-mib 2048
.PHONY: kops-operations-methods-objects
kops-operations-methods-objects: kops-proof-objects
	clang-18 -fsyntax-only -I$(KERNEL)/include/uapi -I$(KERNEL)/tools/include \
	  -I$(KERNEL)/tools/lib runtime/tests/operations_entry_check.c
.PHONY: kops-entry-branch-controls
kops-entry-branch-controls: kops-operations-methods-objects
	set -e; fixture_binary=$$($(PYTHON) -m tools.toolchain test-component_link-test_native_entry_slots); \
	  "$$fixture_binary"

# Compiler-only controls use the retained Kbuild flags without writing objects
# or changing .config. Independent feature paths run through parallel make.
.PHONY: kops-dormant-syntax kops-ftrace-syntax kops-plt-entry-syntax kops-plt-view-syntax kops-plt-task-syntax
kops-dormant-syntax:
	$(MAKE) -j$(JOBS) -f tools/aot/tree.mk T=$(T) \
	  kops-ftrace-syntax kops-plt-entry-syntax kops-plt-view-syntax kops-plt-task-syntax
# Compile the dormant branches without an object or a configuration update.
kops-ftrace-syntax:
	cd $(T)/build && clang-18 @$(CURDIR)/experiments/unapproved-checks/kernel-syntax.rsp \
	  -DCONFIG_FUNCTION_TRACER -DCONFIG_DYNAMIC_FTRACE -DCONFIG_TASKS_RUDE_RCU \
	  -DCC_USING_FENTRY -mfentry \
	  $(abspath $(KERNEL))/kernel/trace/ftrace.c
kops-plt-entry-syntax:
	cd $(T)/build && clang-18 @$(CURDIR)/experiments/unapproved-checks/kernel-syntax.rsp \
	  -DCONFIG_EBPFOS_PLT $(abspath $(KERNEL))/kernel/ebpfos/function_entries.c
kops-plt-view-syntax:
	cd $(T)/build && clang-18 @$(CURDIR)/experiments/unapproved-checks/kernel-syntax.rsp \
	  -DCONFIG_EBPFOS_PLT $(abspath $(KERNEL))/kernel/ebpfos/views.c
kops-plt-task-syntax:
	cd $(T)/build && clang-18 @$(CURDIR)/experiments/unapproved-checks/kernel-syntax.rsp \
	  -DCONFIG_EBPFOS_PLT -DCONFIG_TASKS_RCU $(abspath $(KERNEL))/kernel/ebpfos/rule_tasks.c

.PHONY: kops-rebind-prepared
# Mechanism comparisons retain the completed source/package inputs. Refresh
# only their existing target-BTF binding and pools against the new Native.
kops-rebind-prepared:
	$(MAKE) -f tools/aot/tree.mk T=$(T) -o $(T)/inputs/prepared/preparation.csv \
	  $(T)/inputs/prepared/pools.json
.PHONY: kops-percpu-controls kops-percpu-subset
kops-percpu-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family percpu --output $(RAW)/kops-percpu-controls-$(KOPS_RUN)
.PHONY: kops-percpu-indirect-controls
kops-percpu-indirect-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family percpu_indirect --output $(RAW)/kops-percpu-indirect-controls-$(KOPS_RUN)
kops-percpu-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode MOV64rm,MOV32rm $(if $(KOPS_REPREPARE),--assembly-reprepare,) --output $(RAW)/kops-percpu-subset-$(KOPS_RUN)
.PHONY: kops-preserving-controls kops-preserving-subset
kops-preserving-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family preserving --output $(RAW)/kops-preserving-controls-$(KOPS_RUN)
kops-preserving-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode CLI,STI,PAUSE,LFENCE,MFENCE,SFENCE,CLAC,STAC,TRAP \
	  $(if $(KOPS_REPREPARE),--assembly-reprepare,) --output $(RAW)/kops-preserving-subset-$(KOPS_RUN)
.PHONY: kops-lea-controls kops-lea-subset
kops-lea-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family lea --output $(RAW)/kops-lea-controls-$(KOPS_RUN)
kops-lea-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode LEA64r $(if $(KOPS_REPREPARE),--assembly-reprepare,) --output $(RAW)/kops-lea-subset-$(KOPS_RUN)
.PHONY: kops-rmw-controls kops-rmw-subset
kops-rmw-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family rmw --output $(RAW)/kops-rmw-controls-$(KOPS_RUN)
kops-rmw-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode INC64m,INC32m,DEC32m,OR8mi,AND8mi \
	  --output $(RAW)/kops-rmw-subset-$(KOPS_RUN)
.PHONY: kops-percpu-rmw-controls kops-alternatives-controls kops-alternatives-subset
kops-percpu-rmw-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family percpu_rmw --output $(RAW)/kops-percpu-rmw-controls-$(KOPS_RUN)
kops-alternatives-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family alternatives --output $(RAW)/kops-alternatives-controls-$(KOPS_RUN)
kops-alternatives-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' \
	  --assembly-requires CLAC,STAC,LFENCE --output $(RAW)/kops-alternatives-subset-$(KOPS_RUN)
.PHONY: kops-literal-controls kops-arch-controls kops-arch-subset
kops-literal-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family literals --output $(RAW)/kops-literal-controls-$(KOPS_RUN)
kops-arch-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family architectural --output $(RAW)/kops-arch-controls-$(KOPS_RUN)
kops-arch-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires RDMSR,WRMSR,CPUID,RDTSC,RDTSCP \
	  --output $(RAW)/kops-arch-subset-$(KOPS_RUN)
.PHONY: kops-msr-fault-controls
kops-msr-fault-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family msr_fault --output $(RAW)/kops-msr-fault-controls-$(KOPS_RUN)
.PHONY: kops-flags-controls kops-flags-subset
kops-flags-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family flags --output $(RAW)/kops-flags-controls-$(KOPS_RUN)
kops-flags-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires PUSHF64,POPF64 --output $(RAW)/kops-flags-subset-$(KOPS_RUN)
.PHONY: kops-arithmetic-controls kops-arithmetic-subset
kops-arithmetic-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family arithmetic --output $(RAW)/kops-arithmetic-controls-$(KOPS_RUN)
kops-arithmetic-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode 're:(?:(?:INC|DEC)(?:8|32|64)m|(?:ADD|SUB|AND|OR|XOR)(?:8|32|64)m(?:r|i(?:8|32)?)|(?:BTS|BTR|BTC)(?:32|64)m(?:r|i8))' \
	  --output $(RAW)/kops-arithmetic-subset-$(KOPS_RUN)
.PHONY: kops-port-controls kops-port-subset
kops-port-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family ports --output $(RAW)/kops-port-controls-$(KOPS_RUN)
kops-port-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires OUT8rr,OUT8ir,OUT16rr,OUT32rr,IN32rr,IN32ri \
	  --output $(RAW)/kops-port-subset-$(KOPS_RUN)
.PHONY: kops-exchange-controls kops-exchange-subset
kops-exchange-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family exchange --output $(RAW)/kops-exchange-controls-$(KOPS_RUN)
kops-exchange-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode 're:(?:XCHG|XADD|CMPXCHG)(?:8|32|64)rm' \
	  --output $(RAW)/kops-exchange-subset-$(KOPS_RUN)
.PHONY: kops-condition-controls
kops-condition-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family conditions --output $(RAW)/kops-condition-controls-$(KOPS_RUN)
.PHONY: kops-literal-binding-controls kops-literal-import-controls
kops-literal-binding-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family literal_binding --output $(RAW)/kops-literal-binding-controls-$(KOPS_RUN)
kops-literal-import-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) tools/aot/test_constant_copy.py::test_kernel_data_keeps_its_binding_through_the_import
.PHONY: kops-bits-controls kops-bits-subset
kops-bits-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family bits --output $(RAW)/kops-bits-controls-$(KOPS_RUN)
kops-bits-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode 're:(?:(?:BSF|BSR|TZCNT|LZCNT)(?:32|64)rr|BT(?:32|64)(?:rr|ri8|mr|mi8))' \
	  --assembly-reprepare --output $(RAW)/kops-bits-subset-$(KOPS_RUN)
.PHONY: kops-thunk-controls kops-thunk-subset
kops-thunk-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family thunks --output $(RAW)/kops-thunk-controls-$(KOPS_RUN)
kops-thunk-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires CALL64pcrel32 \
	  --assembly-reprepare --output $(RAW)/kops-thunk-subset-$(KOPS_RUN)
.PHONY: kops-cpu-controls kops-cpu-subset
kops-cpu-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family cpu --output $(RAW)/kops-cpu-controls-$(KOPS_RUN)
kops-cpu-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires MOV64rc,MOV64cr,WBINVD \
	  --assembly-reprepare --output $(RAW)/kops-cpu-subset-$(KOPS_RUN)
.PHONY: kops-port-partial-controls kops-port-partial-subset
kops-port-partial-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family port_partial --output $(RAW)/kops-port-partial-controls-$(KOPS_RUN)
kops-port-partial-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires IN8rr,IN8ri,IN16rr,IN16ri \
	  --assembly-reprepare --output $(RAW)/kops-port-partial-subset-$(KOPS_RUN)
.PHONY: kops-descriptor-controls kops-descriptor-subset
kops-descriptor-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family descriptor --output $(RAW)/kops-descriptor-controls-$(KOPS_RUN)
kops-descriptor-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires LGDT64m,LIDT64m,SGDT64m,SIDT64m \
	  --assembly-reprepare --output $(RAW)/kops-descriptor-subset-$(KOPS_RUN)
.PHONY: kops-absolute-gs-controls kops-absolute-gs-subset
kops-absolute-gs-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family absolute_gs --output $(RAW)/kops-absolute-gs-controls-$(KOPS_RUN)
kops-absolute-gs-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(or $(KOPS_COMPARE_BASELINE),$(KOPS_BASELINE)) \
	  --assembly-opcode '*' --assembly-requires INC32m,DEC32m,INC64m,DEC64m \
	  $(if $(KOPS_PREPARED),--assembly-prepared $(KOPS_PREPARED),--assembly-reprepare) \
	  --output $(RAW)/kops-absolute-gs-subset-$(KOPS_RUN)
.PHONY: kops-stack-barrier-controls kops-stack-barrier-subset kops-halt-subset
kops-stack-barrier-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family stack_barrier --output $(RAW)/kops-stack-barrier-controls-$(KOPS_RUN)
kops-stack-barrier-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires ADD32mi8 --assembly-reprepare \
	  --output $(RAW)/kops-stack-barrier-subset-$(KOPS_RUN)
kops-halt-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires HLT --assembly-reprepare \
	  --output $(RAW)/kops-halt-subset-$(KOPS_RUN)
.PHONY: kops-store-controls kops-store-subset
kops-store-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family store --output $(RAW)/kops-store-controls-$(KOPS_RUN)
kops-store-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires MOV8mr,MOV16mr,MOV32mr,MOV64mr,MOV8mi,MOV16mi,MOV32mi,MOV64mi32 \
	  --assembly-reprepare --output $(RAW)/kops-store-subset-$(KOPS_RUN)
.PHONY: kops-load-controls kops-load-subset
kops-load-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family load --output $(RAW)/kops-load-controls-$(KOPS_RUN)
kops-load-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires MOV8rm,MOV16rm,MOV32rm,MOV64rm,MOVZX16rm8,MOVZX32rm8,MOVZX64rm8,MOVZX32rm16,MOVZX64rm16 \
	  --assembly-reprepare --output $(RAW)/kops-load-subset-$(KOPS_RUN)
.PHONY: kops-typed-exchange-controls kops-typed-exchange-subset kops-half-rmw-controls kops-half-rmw-subset
kops-typed-exchange-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family typed_exchange --output $(RAW)/kops-typed-exchange-controls-$(KOPS_RUN)
kops-typed-exchange-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_COMPARE_BASELINE) \
	  --assembly-opcode '*' --assembly-requires CMPXCHG64rm,XCHG64rm \
	  --assembly-prepared $(KOPS_PREPARED) --output $(RAW)/kops-typed-exchange-subset-$(KOPS_RUN)
kops-half-rmw-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family half_rmw --output $(RAW)/kops-half-rmw-controls-$(KOPS_RUN)
kops-half-rmw-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_BASELINE) \
	  --assembly-opcode '*' --assembly-requires OR16mi8,OR16mr,AND16mi8,AND16mi,ADD16mi8,ADD16mr,SUB16mi8,XOR16mi8,XOR16mr,XADD16rm,XCHG16rm,CMPXCHG16rm,BTS16mr,BTR16mr,BTC16mr,INC16m,DEC16m,BT16mr \
	  --assembly-reprepare --output $(RAW)/kops-half-rmw-subset-$(KOPS_RUN)
.PHONY: kops-readonly-controls kops-readonly-subset
kops-readonly-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family readonly --output $(RAW)/kops-readonly-controls-$(KOPS_RUN)
kops-readonly-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) \
	  --baseline $(RAW)/kops-lea-subset-20261113-literal-cohorts/verification \
	  --assembly-opcode LEA64r \
	  --assembly-prepared $(RAW)/kops-lea-subset-20261113-literal-cohorts/plan/export \
	  --assembly-memory-mib $(or $(KOPS_MEMORY_MIB),2048) --assembly-load-jobs $(or $(KOPS_LOAD_JOBS),0) \
	  --output $(RAW)/kops-readonly-subset-$(KOPS_RUN)
.PHONY: kops-fault-read-controls kops-fault-write-controls kops-call-prepared-subset
kops-fault-read-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family fault_read --output $(RAW)/kops-fault-read-controls-$(KOPS_RUN)

kops-fault-write-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family fault_write --output $(RAW)/kops-fault-write-controls-$(KOPS_RUN)
kops-call-prepared-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_COMPARE_BASELINE) \
	  --assembly-opcode '*' --assembly-requires CALL64pcrel32 \
	  --assembly-prepared $(KOPS_PREPARED) --output $(RAW)/kops-call-prepared-subset-$(KOPS_RUN)
.PHONY: kops-fidelity
KOPS_FIDELITY_CSV ?= experiments/verifier/2026-11-08-raise-verified/kops/fidelity.csv
kops-fidelity:
	PYTHONPATH=$(CURDIR) $(PYTHON) tools/componentizer/whole_kernel/native_sequence_kvm.py \
	  --compiler $(C)/bpf-codegen --kernel-build $(T)/build --image $(IN)/native.bzImage \
	  --inputs $(IN)/native-sequence-control --work $(T)/build/native-sequence-control \
	  --libbpf $(T)/build/tools/bpf/bpftool/libbpf/libbpf.a \
	  --output $(RAW)/kops-fidelity-$(KOPS_RUN) --csv $(KOPS_FIDELITY_CSV) --fidelity $(if $(KOPS_CLAIMS),--claims,) \
	  --kernel-args '$(KOPS_FIDELITY_KERNEL_ARGS)'

# Analyze retained CPU observations; this neither loads code nor gates admission.
KOPS_RETURN_RAW ?= $(RAW)/kops-fidelity-$(KOPS_RUN)
KOPS_RETURN_OUTPUT ?= $(RAW)/kops-return-observations-$(KOPS_RUN)
.PHONY: kops-return-observations
kops-return-observations:
	$(PYTHON) experiments/verifier/2026-11-08-raise-verified/kops/soundness.py \
	  --raw $(KOPS_RETURN_RAW) --output $(KOPS_RETURN_OUTPUT)

.PHONY: kops-native-records
kops-native-records:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m tools.eval.refusals \
	  --census $(KOPS_RECORD_CENSUS) --native-records $(KOPS_RECORD_PREPARED) \
	  --out $(RAW)/kops-native-records-$(KOPS_RUN)

KOPS_RECORD_OPCODES ?= RDTSC,RDTSCP
KOPS_RECORD_NAME ?= timestamp
.PHONY: kops-timestamp-subset kops-record-subset
kops-timestamp-subset: kops-record-subset
kops-record-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(CURDIR)/experiments/verifier/2026-11-08-raise-verified/kops \
	  --baseline $(KOPS_COMPARE_BASELINE) --assembly-opcode '*' --assembly-requires $(KOPS_RECORD_OPCODES) \
	  --assembly-prepared $(KOPS_PREPARED) --output $(RAW)/kops-$(KOPS_RECORD_NAME)-subset-$(KOPS_RUN)

.PHONY: kops-provider-host kops-literal-source-subset
kops-provider-host:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tools/aot/test_census.py::test_in_place_source_import_refresh_keeps_complete_provider_modules

kops-literal-source-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --literal-group $(KOPS_LITERAL_CENSUSES) \
	  --output $(RAW)/kops-literal-source-subset-$(KOPS_RUN)

.PHONY: kops-string-controls kops-string-subset
kops-string-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --kops-controls --kops-family strings --output $(RAW)/kops-string-controls-$(KOPS_RUN)
kops-string-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --assembly-group $(RAW)/kops-ranking-$(KOPS_RUN) --baseline $(KOPS_COMPARE_BASELINE) \
	  --assembly-opcode '*' --assembly-requires MOVSB,STOSB \
	  --assembly-prepared $(KOPS_PREPARED) --output $(RAW)/kops-string-subset-$(KOPS_RUN)

.PHONY: kops-frame-preservation-controls
.PHONY: kprog-linker
kprog-linker:
	$(PYTHON) -m tools.eval.whole_image.kprog --build-linker --tree $(T) --jobs $(JOBS)

.PHONY: kops-linked-operation-inputs
kops-linked-operation-inputs:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --linked-operation-inputs $(KOPS_OPERATION_INPUTS) --output $(RAW)/kops-linked-operation-inputs-$(KOPS_RUN)

.PHONY: kops-repair-linked-inputs
.PHONY: kops-linked-model-observations
kops-linked-model-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --linked-model-observations $(KOPS_LINKED_INPUTS) --family "$(KOPS_FAMILY)" \
	  $(if $(KOPS_MODEL_ENTRY),--model-entry $(KOPS_MODEL_ENTRY)) \
	  $(if $(KOPS_MODEL_LOAD_JOBS),--model-load-jobs $(KOPS_MODEL_LOAD_JOBS)) \
	  --output $(RAW)/kops-linked-model-observations-$(KOPS_RUN)

kops-repair-linked-inputs:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --linked-operation-inputs $(KOPS_OPERATION_INPUTS) --repair-linked-inputs $(KOPS_LINKED_INPUTS) \
	  --empty-stream-fix --output $(RAW)/kops-linked-operation-inputs-$(KOPS_RUN)

.PHONY: kops-source-ranking kprog-install
kops-source-ranking:
	mkdir -p $(RAW)/kops-source-ranking-$(KOPS_RUN)
	P_X86_INLINE_MC_REPORT=$(RAW)/kops-source-ranking-$(KOPS_RUN)/inline-mc.json JOBS=$(JOBS) opt-18 \
	  -load-pass-plugin=$(C)/assembly.so -passes=p-x86-inline-mc-inventory,verify \
	  -disable-output $(IN)/linked-ir.bc
	$(PYTHON) -m tools.eval.refusals --tree $(T) \
	  --inline-mc-report $(RAW)/kops-source-ranking-$(KOPS_RUN)/inline-mc.json \
	  --compilation $(T)/units/compilation.json --out $(RAW)/kops-source-ranking-$(KOPS_RUN)
kprog-install:
	$(PYTHON) -m tools.eval.whole_image.kprog --archives $(RAW)/kprog-archives

.PHONY: kops-operation-inputs
kops-operation-inputs:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --operation-inputs $(or $(KOPS_SOURCE_RANKING),$(RAW)/kops-source-ranking-$(KOPS_RUN)) \
	  --output $(RAW)/kops-operation-inputs-$(KOPS_RUN) $(if $(KOPS_FAMILY),--family "$(KOPS_FAMILY)")

.PHONY: kops-segment-observations
kops-segment-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) \
	  --segment-observations $(RAW)/kops-operation-inputs-$(KOPS_RUN) \
	  --output $(RAW)/kops-segment-observations-$(KOPS_RUN)

.PHONY: kops-lea-observations
kops-lea-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) \
	  --lea-observations $(or $(KOPS_OPERATION_INPUTS),$(RAW)/kops-operation-inputs-$(KOPS_RUN)) \
	  --output $(RAW)/kops-lea-observations-$(KOPS_RUN)

.PHONY: kops-lea-code-observations
kops-lea-code-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) \
	  --lea-code-observations $(KOPS_OPERATION_INPUTS) --output $(RAW)/kops-lea-code-observations-$(KOPS_RUN)

.PHONY: kops-lea-model
kops-lea-model:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --formal-patches $(KOPS_FORMAL_PATCHES) --formal-targets X86LeaHandler --output $(RAW)/kops-lea-model-$(KOPS_RUN)

.PHONY: kops-ud2-model
.PHONY: kops-call-model
.PHONY: kops-lea-relocation-model
.PHONY: kops-lea-self-model
kops-lea-self-model:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) --lean-threads 1 \
	  --formal-targets tv:NativeLinkRelocation \
	  --formal-patches $(KOPS_FORMAL_PATCHES) \
	  --output $(RAW)/kops-lea-self-model-$(KOPS_RUN)

.PHONY: kops-lea-relocation-contexts
.PHONY: kops-lea-boundary-observations
.PHONY: kops-lea-self-observations
.PHONY: kops-register-observations
.PHONY: kops-oracle-observations
kops-oracle-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --oracle-observations $(KOPS_ORACLE_SOURCES) \
	  --output $(RAW)/kops-oracle-observations-$(KOPS_RUN)
kops-register-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) --register-observations \
	  $(if $(KOPS_REGISTER_STACK_ALIASES),--register-stack-aliases) \
	  $(if $(KOPS_REGISTER_DISPATCH),--register-dispatch) \
	  $(if $(KOPS_REGISTER_BPF),--register-bpf) \
	  --output $(RAW)/kops-register-observations-$(KOPS_RUN)

kops-lea-self-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --lea-boundary-observations --lea-boundary-kind self \
	  --output $(RAW)/kops-lea-boundary-observations-$(KOPS_RUN)

kops-lea-boundary-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --lea-boundary-observations \
	  --output $(RAW)/kops-lea-boundary-observations-$(KOPS_RUN)

kops-lea-relocation-contexts:
	$(PYTHON) -m tools.eval.whole_image.kprog --jobs $(JOBS) \
	  --lea-relocation-contexts $(KOPS_OPERATION_INPUTS) --formal-results $(KOPS_LEA_MODEL) \
	  --output $(RAW)/kops-lea-relocation-contexts-$(KOPS_RUN)

kops-lea-relocation-model:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) --lean-threads 1 \
	  --formal-targets tv:NativeLinkRelocation \
	  --formal-patches $(KOPS_FORMAL_PATCHES) \
	  --output $(RAW)/kops-lea-relocation-model-$(KOPS_RUN)

kops-call-model:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  $(if $(KOPS_LEAN_THREADS),--lean-threads $(KOPS_LEAN_THREADS)) \
	  $(if $(filter 0,$(KOPS_LEAN_ASYNC)),--no-lean-async) \
	  --formal-patches $(KOPS_FORMAL_PATCHES) \
	  --formal-targets $(or $(KOPS_FORMAL_TARGETS),tv:NativeLinkRelocationTable tv:ControlABIComposition) \
	  --output $(RAW)/kops-call-model-$(KOPS_RUN)

kops-ud2-model:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  $(if $(KOPS_LEAN_THREADS),--lean-threads $(KOPS_LEAN_THREADS)) \
	  --formal-patches $(KOPS_FORMAL_PATCHES) --formal-targets Reference.X86 Refinement.X86Dispatcher --output $(RAW)/kops-ud2-model-$(KOPS_RUN)

.PHONY: kops-ud2-model-trace
kops-ud2-model-trace:
	mkdir -p $(RAW)/kops-ud2-model-$(KOPS_RUN)
	strace -f -e trace=mmap,mprotect,clone,clone3 -o $(RAW)/kops-ud2-model-$(KOPS_RUN)/threads.log \
	  $(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  $(if $(KOPS_LEAN_THREADS),--lean-threads $(KOPS_LEAN_THREADS)) \
	  $(if $(filter 0,$(KOPS_LEAN_ASYNC)),--no-lean-async) \
	  --formal-patches $(KOPS_FORMAL_PATCHES) \
	  --formal-targets $(or $(KOPS_FORMAL_TARGETS),Reference.X86 Refinement.X86Dispatcher) \
	  --output $(RAW)/kops-ud2-model-$(KOPS_RUN)

.PHONY: kops-ud2-contexts kops-ud2-observations kops-bug-return-model
kops-scalar-choice-model: kops-bug-return-model
kops-bug-return-model:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) --lean-threads 1 \
	  --formal-targets tv:NativeLinkRelocation \
	  --formal-patches $(KOPS_FORMAL_PATCHES) \
	  --output $(RAW)/kops-bug-return-model-$(KOPS_RUN)

kops-ud2-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --ud2-observations $(KOPS_OPERATION_INPUTS) --output $(RAW)/kops-ud2-observations-$(KOPS_RUN)

kops-ud2-contexts:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --ud2-contexts $(KOPS_OPERATION_INPUTS) $(if $(KOPS_BUG_MODEL),--formal-results $(KOPS_BUG_MODEL)) \
	  --output $(RAW)/kops-ud2-contexts-$(KOPS_RUN)

.PHONY: kops-family-dispositions
.PHONY: kops-call-contexts
kops-call-contexts:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --call-contexts $(KOPS_OPERATION_INPUTS) --output $(RAW)/kops-call-contexts-$(KOPS_RUN)

.PHONY: kops-call-bodies
.PHONY: kops-call-relocations
kops-call-relocations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --call-contexts $(KOPS_OPERATION_INPUTS) --native-call-relocations --output $(RAW)/kops-call-contexts-$(KOPS_RUN)

kops-call-bodies:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --call-contexts $(KOPS_OPERATION_INPUTS) --native-call-bodies --output $(RAW)/kops-call-contexts-$(KOPS_RUN)

kops-family-dispositions:
	$(PYTHON) -m tools.eval.whole_image.kprog \
	  --operation-family $(KOPS_OPERATION_INPUTS) \
	  --output $(RAW)/kops-family-dispositions-$(KOPS_RUN) $(if $(KOPS_FAMILY),--family "$(KOPS_FAMILY)") \
	  $(if $(KOPS_LINKED_INPUTS),--proof-linked-inputs $(KOPS_LINKED_INPUTS)) \
	  $(if $(KOPS_ADDITIONAL_PROOFS),--additional-proof-results $(KOPS_ADDITIONAL_PROOFS)) \
	  $(if $(KOPS_PROOF_RESULTS),--proof-results $(KOPS_PROOF_RESULTS))

.PHONY: kops-fault-observations
kops-fault-observations:
	$(PYTHON) -m tools.eval.whole_image.kprog --tree $(T) --jobs $(JOBS) \
	  --fault-observations $(KOPS_OPERATION_INPUTS) --output $(RAW)/kops-fault-observations-$(KOPS_RUN) \
	  $(if $(KOPS_OPCODE_ONLY),--fault-fragment)

.PHONY: kops-pool-preparation-controls
kops-pool-preparation-controls: native tools $(T)/inputs/exporter/image_export
	$(PYTHON) -c 'import sys; from tools.kvm_guest import write_case_arguments; write_case_arguments(sys.argv[1], "runtime/tests/test_section_metadata_kvm.py", sys.argv[2:])' \
	  $(RAW)/kops-pool-preparation-$(KOPS_RUN)/guest-config.json \
	  --census-compiler $(C)/census-unit --pool-codegen $(C)/bpf-codegen \
	  --symbol-export-driver $(IN)/exporter/image_export
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q --guest --kernel-image $(IN)/native.bzImage \
	  --guest-results $(RAW)/kops-pool-preparation-$(KOPS_RUN) \
	  --guest-config $(RAW)/kops-pool-preparation-$(KOPS_RUN)/guest-config.json \
	  runtime/tests/test_section_metadata_kvm.py::test_source_constant_pools_reach_the_image_link

.PHONY: kops-binding-tools kops-binding-controls kops-binding-preparation-controls kops-parameter-controls
.PHONY: kops-source-writer-finish
kops-source-writer-finish:
	for writer in $(KOPS_SOURCE_WRITER_PIDS); do tail --pid=$$writer --sleep-interval=2 -f /dev/null; done
	$(if $(KOPS_SOURCE_WRITER_LOG),cp -- $(KOPS_SOURCE_WRITER_LOG) $(RAW)/source-writer-$(KOPS_RUN).log,:)
kops-parameter-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/aot/test_census.py::test_boot_body_and_native_call_survive_packaging
kops-binding-tools:
	git log -1 --oneline
	git -C kernel log -1 --oneline
	$(PYTHON) -m tools.toolchain --target census-unit --target bpf-codegen \
	  --target units --target abi.so --target subprograms.so --target test-aot-koperation_calls --output $(C)
kops-binding-preparation-controls: KOP_BINDING_PREPARE_ONLY=1
kops-binding-preparation-controls: kops-binding-controls
kops-binding-controls: $(T)/inputs/native.btf $(if $(KOPS_BINDING_REUSE_DRIVER),,$(T)/inputs/exporter/image_export)
	$(PYTHON) -c 'import sys; from tools.kvm_guest import write_case_arguments; write_case_arguments(sys.argv[1], "tools/aot/test_bind_koperations.py", sys.argv[2:])' \
	  $(RAW)/kops-bindings-$(KOPS_RUN)/guest-config.json \
	  --codegen $(C)/bpf-codegen --export-driver $(IN)/exporter/image_export \
	  --census-compiler $(C)/census-unit --pahole $(T)/pahole \
	  $(if $(KOP_BINDING_PREPARE_ONLY),--prepare-only) \
	  $(if $(KOP_PURE_COUNT_CONTROL),--count-control '$(subst ','"'"',$(KOP_PURE_COUNT_CONTROL))')
	PYTHONPATH=$(CURDIR) TMPDIR=/var/tmp \
	  $(PYTHON) -m pytest -q --guest --kernel-image $(IN)/native.bzImage \
	  --guest-results $(RAW)/kops-bindings-$(KOPS_RUN) \
	  --guest-config $(RAW)/kops-bindings-$(KOPS_RUN)/guest-config.json \
	  tools/aot/test_bind_koperations.py::test_rebound_operation_exports_and_executes

$(T)/inputs/workloads/trusted-load: runtime/tests/trusted_load_check.c $(T)/build/tools/bpf/bpftool/libbpf/libbpf.a
	mkdir -p $(dir $@)
	clang-18 -O2 -static \
	  -Ikernel/tools/lib -Ikernel/tools/include/uapi -Ikernel/include/uapi \
	  $< $(T)/build/tools/bpf/bpftool/libbpf/libbpf.a -lelf -lz -lzstd -o $@

kops-frame-preservation-controls: $(T)/inputs/workloads/trusted-load
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --instruction-preservation --output $(RAW)/kops-frame-preservation-$(KOPS_RUN)

.PHONY: kops-aot-boot
kops-aot-boot:
	-PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --irq-restore-diagnosis __down_trylock_console_sem queue_work_on \
	  --output $(RAW)/kops-irq-restore-$(KOPS_RUN)
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/usecases/component-composition/rodata_probe.py \
	  --tree $(T) --run $(KOPS_RUN) --kernel-args 'loglevel=8' --memory 8192

.PHONY: kops-export-recovery
kops-export-recovery:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --cohort $(or $(KOPS_COHORT),$(T)/inputs/export/receipt.json) --baseline $(KOPS_BASELINE) \
	  --output $(RAW)/kops-export-recovery-$(KOPS_RUN)

# Replay chosen entries of a retained census batch against the image the tree
# holds now, so a verifier repair is measured on the definitions it touches in
# minutes instead of by a whole census. The plan, files and command come from
# the retained batch; nothing is written into the census. KOPS_FAMILY_DIAGNOSTIC
# narrows the plan to the entries whose retained diagnostic starts with it.
.PHONY: verified-replay
verified-replay:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m tools.aot.replay_batch \
	  --census $(KOPS_BASELINE) --diagnostic $(KOPS_FAMILY_DIAGNOSTIC) \
	  $(if $(KOPS_REPLAY_BATCHES),--batches $(KOPS_REPLAY_BATCHES)) \
	  --memory-mib $(or $(KOPS_MEMORY_MIB),4096) --load-jobs $(or $(KOPS_LOAD_JOBS),2) \
	  --load-cpu-seconds $(or $(KOPS_LOAD_CPU_SECONDS),60) \
	  --output $(RAW)/verified-replay-$(KOPS_RUN)
