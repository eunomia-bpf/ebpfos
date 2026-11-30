# One rung in one persistent build tree, with make's own dependency rules
# (docs/design/engineering.md, "Three minutes from edit to boot").
#
#   make -f tools/aot/tree.mk T=<tree> [KERNEL=<kernel checkout>] [JOBS=16] <target>
#   make -f tools/aot/tree.mk T=<tree> OUT=<records> [RUNG=<rung>] image
#
#   image     the one build entry point: switch the rung, then run the steps
#             (IMAGE_TARGETS, default "config boot") recording each one's rc
#             and wall time under OUT. Lanes call this, not a second script.
#   sync      point T/kernel at the project's sole kernel submodule
#   native    Kbuild in T/build, which relinks only when a source changed
#   tools     compiler tools from the shared Ninja build
#   units     Source units (tools/aot/units.mk)
#   export    preparation, pools and A for what changed upstream
#   aot       the AOT image, linked again only when its inputs change
#   boot      B: compare the AOT image's boot with native
#
# A step whose output comes out byte-identical keeps the old file and time, so
# later rules do not rerun. Nothing here deletes an output to rebuild it.
#
# Each named step reaches the steps before it (audit 2026-11-07 F08): boot runs
# aot, aot runs export, export runs units, units runs native and tools, native
# runs sync and installs pahole. Each one is make-incremental inside, so an unchanged step
# costs its check only.

PYTHON ?= python3
# Full-corpus evidence includes verified loads taking22CPU-seconds: the64-row
# short control cannot justify a1-second census limit. Preserve that known
# tail with6144MiB/4loads/60CPU-seconds (VERIFIED,2026-11-16). Parallel guests
# remain bounded by census_export's memory capacity. Definitions unchanged.
CENSUS_MEMORY_MIB ?= 6144
CENSUS_LOAD_JOBS ?= 4
CENSUS_LOAD_CPU_SECONDS ?= 60
# KOPS827 validated ONLY its retained64-entry short control at4096/0/1:
# 45verified,16refused,3budget_exceeded,zeroOOM,all45previousadmissionsheld.
# Controls and full censuses state their own parameters independently.
BATCH_MEMORY_MIB ?= 4096
BATCH_LOAD_JOBS ?= 0
BATCH_LOAD_CPU_SECONDS ?= 1
JOBS ?= 16
# The rung and its workload; the recipe depends on both (audit 2026-11-07 F28).
# The tree's own recipe records the configuration it holds, and the measurement
# command publishes by that record; RUNG is set when a tree is (re)configured.
# A job that states RUNG wins over the tree's record: `make ... RUNG=02-network
# boot` on a tree that records 04-isolation used to boot rung4's workload while
# the recipe line said --rung 02-network, so the numbers were published under a
# configuration the workload never ran. A bare `make boot` still uses the
# tree's recorded rung.
RUNG ?=
TREE_RUNG = $(shell $(PYTHON) -m tools.aot.tree rung --tree $(T))
WORKLOAD ?= experiments/aot/a3d/rung$(patsubst 0%,%,$(firstword $(subst -, ,$(or $(RUNG),$(TREE_RUNG)))))/config.json
KERNEL ?= kernel
IN := $(T)/inputs
RAW := $(T)/raw
C := $(T)/compiler
UNITS := $(MAKE) -f tools/aot/units.mk T=$(T)
# Helpers beside retained readers do not request Source. Normal image stages do.
RETAINED_TARGETS := verified-inputs verified-package verified-reload verified-census
SOURCE_TARGETS := all units export aot boot
ENTRY_TARGETS = $(if $(filter image,$(MAKECMDGOALS)),$(IMAGE_TARGETS),$(MAKECMDGOALS))
RETAINED_ONLY = $(and $(filter $(RETAINED_TARGETS),$(ENTRY_TARGETS)),$(if $(filter $(SOURCE_TARGETS),$(ENTRY_TARGETS)),,1))

.PHONY: all sync image native tools features units export aot
all: boot

# The one image entry point: switch the rung, then build it, recording each
# step's rc and wall time. A lane that needs a recorded build calls this, not a
# second script -- `tools/aot/step_profile record` keeps the cpu sampler beside
# the step times. OUT names where the records land; IMAGE_TARGETS overrides the
# steps (the default config+boot). `boot` reaches every stage, so a caller that
# only wants the image states no targets at all.
IMAGE_TARGETS ?= config boot
FUNCTION_EVENTS ?=
FUNCTION_EVENT_ARGS = $(if $(FUNCTION_EVENTS),--function-events '$(subst ','"'"',$(FUNCTION_EVENTS))')
MEASUREMENT_COMMAND = $(PYTHON) -m tools.eval $(FUNCTION_EVENT_ARGS) measure
BUILD_TARGETS = $(if $(filter-out rung-build,$(IMAGE_TARGETS)),$(IMAGE_TARGETS),config boot)
ifneq ($(filter image rung-build,$(MAKECMDGOALS)),)
# Stage order is serial; each heavy producer retains its own bounded parallelism.
.NOTPARALLEL:
_IMAGE_SHELL := $(SHELL)
_IMAGE_SHELLFLAGS := $(.SHELLFLAGS)
$(foreach target,$(BUILD_TARGETS),$(eval $(target): _IMAGE_STEP := $(target)))
$(BUILD_TARGETS): override SHELL := $(PYTHON)
$(BUILD_TARGETS): override .SHELLFLAGS = -m tools.aot.step_profile shell '$(subst ','"'"',$(OUT))' '$(_IMAGE_STEP)' '$(_IMAGE_SHELL)' '$(_IMAGE_SHELLFLAGS)'
endif
image: image-wait $(BUILD_TARGETS)
	$(PYTHON) -m tools.aot.step_profile finish '$(subst ','"'"',$(OUT))'

.PHONY: image-wait
image-wait:
	$(if $(WAIT_FOR),$(PYTHON) -m tools.aot.tree wait-and-build --tree '$(T)' --rung $(RUNG) --wait-for '$(WAIT_FOR)' --out '$(OUT)' --timeout $(or $(TIMEOUT),0) --jobs $(JOBS) --measure-targets '$(BUILD_TARGETS)' --wait-only $(if $(KERNEL_REVISION),--kernel-revision '$(KERNEL_REVISION)',),:)

# The tree's rung: run once to switch it; a later native then rebuilds what
# the configuration changed.
.PHONY: config
config:
	$(PYTHON) -m tools.aot.tree config --tree $(T) --kernel $(KERNEL) $(if $(RUNG),--rung $(RUNG),) \
	  $(foreach f,$(EXTRA_CONFIG),--extra-fragment $(f))

sync:
	$(PYTHON) -m tools.aot.tree sync --tree $(T) --kernel $(KERNEL)

# pahole is a compiler tool of the tree: tools installs it, and the Native link
# that runs it depends on it (audit F09).
$(T)/pahole: FORCE
	$(PYTHON) -m tools.toolchain pahole --output $@

# The Native link and every reader below take their configuration from
# $(T)/kernel.config, and until 2026-11-20 that file had no rule at all: it
# appeared only when someone typed `make config`. A census submitted as
# RUNG=04-isolation then read whichever configuration the tree happened to
# hold and labelled the result isolation (the censuses on disk separate
# cleanly -- PTVIEW 0/0/0, 0/1/0, 1/1/1 -- so the file, not the label, says
# what was measured). `config` is that file's one writer; making it a
# prerequisite of the targets that read it runs it first, and
# write_if_changed keeps an unchanged rung's bytes and mtime, so a repeat
# costs the 10 s configure and wakes nothing downstream.
native: sync $(T)/pahole config
	$(PYTHON) -m tools.aot.build --kernel-source $(T)/kernel --work $(T)/build \
	  --inputs $(IN) --config $(T)/kernel.config --native-ir $(IN)/linked-ir.bc \
	  --pahole scripts/pahole-globals.sh --pahole-binary $(T)/pahole --native-only --jobs $(JOBS)

tools: $(T)/pahole
	$(UNITS) tools

# The capture boots the native image. Its table replaces the old one only when
# the bytes differ; the stamp records that the capture ran.
features: $(T)/features.stamp
$(T)/features.stamp: $(IN)/native.bzImage $(IN)/native.vmlinux
	mkdir -p $(T)/features.capture
	$(PYTHON) tools/compiler.py sections capture-features $(IN)/native.bzImage $(IN)/native.vmlinux $(T)/features.capture
	@# A rebuilt native image whose feature bits are identical changes no fact a
	# lowerer reads, so the stamp keeps its time and nothing downstream reruns.
	# Touching it unconditionally made every native relink re-extract and
	# re-verify all 29,422 definitions (operator: 为啥任何改动都要把三步全部重跑一遍?).
	@if cmp -s $(T)/features.capture/feature-bits.tsv $(IN)/feature-bits.tsv; then \
	  :; \
	else \
	  cp $(T)/features.capture/feature-bits.tsv $(IN)/feature-bits.tsv; touch $@; \
	fi

# units.mk decides which units to lower; compilation.json changes only when a
# unit's result does. Each stage recipe depends on the tree's kernel.config,
# so a configuration switch reruns exactly the stages the rung changes.
units: native tools $(T)/units/compilation.json
# Its time changes only when a per-CPU variable moves.
$(IN)/percpu-layout.tsv: $(IN)/native.vmlinux tools/aot/tree.py
	$(PYTHON) -m tools.aot.tree percpu-layout --tree $(T)
# The unit stage is incremental through units.mk's own edges: extract rewrites
# the rule set only when the linked IR, the module list, the units tool or the
# stage recipes change, and every unit re-lowers only when its previous
# bitcode or its own plugin changed. It must not be a FORCE target: that
# re-extracted all 31,289 unit rules on every edit, which is what made one
# changed definition cost the whole corpus (run 2026-11-12, times.txt).
ifeq ($(RETAINED_ONLY),)
$(T)/units/compilation.json: native tools $(T)/features.stamp $(IN)/native-readers.bc
	$(UNITS) -j$(JOBS) all
else
$(T)/units/compilation.json: ;
endif
FORCE:

# Facts read from the Native image. Each one is replaced only when its bytes
# change; a stamp records that the read ran, and the fact's rule has an empty
# recipe, so make reads its actual time: an equal fact keeps its old time and
# wakes nothing, and the read does not run again until the image changes
# (audit 2026-11-07 F20, F21).
$(RAW)/native.btf.stamp: $(IN)/native.vmlinux
	mkdir -p $(RAW)
	llvm-objcopy-18 -O binary --only-section=.BTF $< $(IN)/native.btf.new
	cmp -s $(IN)/native.btf.new $(IN)/native.btf || mv $(IN)/native.btf.new $(IN)/native.btf
	touch $@
$(IN)/native.btf: $(RAW)/native.btf.stamp ;

# The source-layout plugin is a prerequisite of the stages below, so it needs a
# rule of its own: `lower_unit --tools` installed it from inside a recipe, and
# under -j make then reported "No rule to make target .../types.so, needed by
# .../native-sections.tsv" whenever a Native relink made that fact stale before
# the tools recipe had run (job 1795, 2026-11-20). The recipe writes through
# write_if_changed semantics in the installer, so an unchanged tool keeps its
# time and wakes nothing downstream.
$(C)/types.so: tools/componentizer/btf/btf_model.cpp tools/toolchain/targets.cmake
	mkdir -p $(C)
	$(PYTHON) -m tools.toolchain types.so --output $@

# The one fact packaging reads out of native.o: each function's section. It is
# written through write_if_changed, so a relink that adds no section keeps the
# file and its time and re-packages nothing, while a real section change still
# does (operator, 2026-11-18: "verifier 要确保不允许重新编译").
$(IN)/native-sections.tsv: $(IN)/native.o tools/aot/tree.py $(C)/types.so
	$(PYTHON) -m tools.aot.tree sections --tree $(T)

# The linked IR reduced to the bodies a readonly reader can import, with the
# metadata they reach (component_link::keepNativeReaders). The types stage
# opens it for each unit in place of the whole linked IR.
$(RAW)/native-readers.stamp: $(IN)/linked-ir.bc $(C)/types.so
	mkdir -p $(RAW)
	opt-18 -load-pass-plugin=$(C)/types.so -passes=ebpfos-native-readers $(IN)/linked-ir.bc \
	  -o $(IN)/native-readers.bc.new > $(RAW)/native-readers.log
	cmp -s $(IN)/native-readers.bc.new $(IN)/native-readers.bc || mv $(IN)/native-readers.bc.new $(IN)/native-readers.bc
	touch $@
$(IN)/native-readers.bc: $(RAW)/native-readers.stamp ;

EXPORTER_SOURCES := $(wildcard runtime/aot/*.c runtime/aot/*.h runtime/link/*.c runtime/link/*.h)
$(IN)/exporter/image_export: $(EXPORTER_SOURCES)
	$(PYTHON) -m tools.aot.build_export --kernel-source $(T)/kernel --output $(IN)/exporter

$(RAW)/native-symbols.stamp: $(IN)/native.vmlinux $(C)/native-functions
	mkdir -p $(RAW)
	$(C)/native-functions $(IN)/native.vmlinux > $(RAW)/native-symbols.log.new
	cmp -s $(RAW)/native-symbols.log.new $(RAW)/native-symbols.log || mv $(RAW)/native-symbols.log.new $(RAW)/native-symbols.log
	touch $@
$(RAW)/native-symbols.log: $(RAW)/native-symbols.stamp ;

$(RAW)/native-entry-roles.stamp: $(IN)/linked-ir.bc $(IN)/source-modules.json $(IN)/native.vmlinux $(C)/link-units
	mkdir -p $(RAW)
	$(PYTHON) -m tools.aot.tree roles --tree $(T) > $(RAW)/native-entry-roles.log.new
	cmp -s $(RAW)/native-entry-roles.log.new $(RAW)/native-entry-roles.log || mv $(RAW)/native-entry-roles.log.new $(RAW)/native-entry-roles.log
	touch $@
$(RAW)/native-entry-roles.log: $(RAW)/native-entry-roles.stamp ;

# tree callable writes the table only when it changes.
$(RAW)/native-callable.stamp: $(RAW)/native-symbols.log $(RAW)/native-entry-roles.log
	$(PYTHON) -m tools.aot.tree callable --tree $(T)
	touch $@
$(IN)/native-callable-symbols.txt: $(RAW)/native-callable.stamp ;

# Each step also depends on its own code (audit 2026-11-07 F05).
CENSUS_CODE := tools/aot/census.py tools/aot/sections.py tools/aot/reemit.py runtime/link/pipeline.py
POOLS_CODE := tools/aot/prepare_image_inputs.py tools/aot/bind_koperations.py tools/aot/constant_pools.py \
  tools/aot/frames.py tools/aot/prepare.py runtime/link/image.py
$(IN)/prepared/preparation.csv: $(IN)/percpu-layout.tsv $(T)/units/compilation.json $(wildcard $(T)/units/*/lowered.bc) $(IN)/native-sections.tsv $(IN)/native.btf $(IN)/native-callable-symbols.txt $(C)/census-unit $(C)/bpf-codegen $(C)/types.so $(CENSUS_CODE)
	$(PYTHON) -m tools.aot.census --census $(T)/units --native $(IN)/native.o --output $(IN)/prepared \
	  --compiler $(C)/census-unit --codegen $(C)/bpf-codegen --jobs $(JOBS) \
	  --native-symbols $(IN)/native-callable-symbols.txt --object-arguments $(C)/types.so \
	  $(if $(RETAINED_ONLY),--reuse-providers,) \
	  $(if $(wildcard $(IN)/prepared/preparation.csv),--reuse-prepared $(IN)/prepared)
	touch $@

$(RAW)/bindings.stamp: $(IN)/native.vmlinux $(C)/koperation-ids
	mkdir -p $(RAW)
	$(C)/koperation-ids $(IN)/native.vmlinux $(IN)/native.vmlinux > $(RAW)/bindings.log.new
	cmp -s $(RAW)/bindings.log.new $(RAW)/bindings.log || mv $(RAW)/bindings.log.new $(RAW)/bindings.log
	touch $@
$(RAW)/bindings.log: $(RAW)/bindings.stamp ;

$(IN)/prepared/pools.json: $(IN)/prepared/preparation.csv $(RAW)/bindings.log $(C)/constant-names $(C)/bpf-codegen $(C)/census-unit $(C)/koperation-ids $(IN)/native.btf $(POOLS_CODE)
	$(PYTHON) -m tools.aot.prepare_image_inputs --inputs $(IN)/prepared --names-tool $(C)/constant-names \
	  --bindings $(RAW)/bindings.log --codegen $(C)/bpf-codegen --jobs $(JOBS) \
	  --target-image $(IN)/native.btf --census-unit $(C)/census-unit --koperation-ids $(C)/koperation-ids
	touch $@

# A. Failed loads are listed in export/receipt.json; a function A could not
# load stays native, and B runs on what A exported.
#
# The image depends on the compiler, the JIT and the driver, never on the verifier:
# every definition loads through the one trusted load, so a verifier verdict is a
# label in the measurement and a verifier edit rebuilds nothing here (coordinator,
# 2026-11-14). The JIT stays, because its object IS the code the image embeds.
#
# The Native link produces the verifier and JIT archives in the same run, after make
# read this file, so they are named rather than wildcarded.
VERIFIER := $(T)/build/kernel/bpf/built-in.a
JIT := $(T)/build/kernel/bpf/core.o $(T)/build/arch/x86/net/built-in.a
export: units $(IN)/export/manifest.json
$(IN)/export/manifest.json: $(IN)/prepared/pools.json $(IN)/exporter/image_export $(JIT) $(IN)/native.o \
    tools/aot/export.py tools/aot/census_export.py tools/aot/jit.py tools/aot/native_sequence.py \
    tools/aot/elf.py tools/aot/place_sections.py
	$(PYTHON) -m tools.aot.census_export --files $(IN)/prepared/export/files.json \
	  --constant-pools $(IN)/prepared/pools.json --driver $(IN)/exporter/image_export \
	  --kernel-image $(IN)/native.bzImage --run $(RAW)/verification-kvm --output $(IN)/export \
	  --native $(IN)/native.o --objtool $(T)/build/tools/objtool/objtool \
	  --config $(T)/kernel.config --source-config $(T)/kernel.config \
	  --verifier-inputs $(VERIFIER) --jit-inputs $(JIT) $(if $(EXPORT_JOBS),--jobs $(EXPORT_JOBS),)
	touch $@

# Component discovery reads the same Native/source modules and retained
# optimizer inputs. It neither relowers Source nor loads any BPF programs.
.PHONY: components
components: native tools
	$(PYTHON) -m tools.aot.tree components --tree $(T)

# Focused closure controls use this tree's one persistent compiler build.
.PHONY: components-control
components-control: tools
	$(PYTHON) -m pytest -q \
	  tools/eval/whole_image/test_component_census.py::test_component_object_keeps_entries_and_private_members \
	  tools/eval/whole_image/test_component_census.py::test_inlined_member_follows_its_containing_component_load \
	  runtime/tests/test_component_version.py::test_cgroup_targets_keep_each_programs_actual_provider

# Compile the shared off-path observer before component experiments use it.
.PHONY: components-object-control
components-object-control: native
	$(PYTHON) -c 'from pathlib import Path; from runtime.native.native_build import observer_module; t=Path("$(T)"); print(observer_module(t/"build", t/"kernel", t/"runtime-observer", pahole=Path.cwd()/"scripts/pahole-globals.sh"))'

# Exercise discovery with shared private holders, table callbacks and syscalls.
.PHONY: components-discovery-control
components-discovery-control: native tools
	$(MAKE) -f runtime/measure/Makefile T=$(T) minimal-holder-assets
	$(PYTHON) -m pytest -q --guest --minimal-holders-inputs=$(T)/inputs/workloads/minimal-holders \
	  --kernel-image=$(IN)/native.bzImage --guest-results=$(RAW)/component-discovery-$$(date -u +%Y%m%dT%H%M%SZ) \
	  runtime/tests/test_minimal_components_kvm.py::test_private_callback_holders

# Match retained Source units to this Native configuration through make.
.PHONY: components-prepare
components-prepare: units
	$(PYTHON) tools/eval/composition/prepare.py --tree $(T)

# Run prepared versions without repeating their Source compilation.
.PHONY: components-run
components-run: native tools components-object-control
	$(PYTHON) tools/eval/composition/run.py --tree $(T) --run $$(date -u +%Y%m%dT%H%M%SZ) --witness

# Whole-chain specialization reads this configuration's completed Native input.
# It does not depend on full Source, export or the compiled image.
SPECIAL := $(IN)/usecases/specialization
SPECIAL_SOURCE := experiments/usecases/uc1-specialized/codegen/e2-whole-chain
$(C)/version-object: tools/componentizer/component_link/version_object.cpp tools/componentizer/component_link/code_dependencies.h tools/toolchain/targets.cmake
	mkdir -p $(C)
	$(PYTHON) -m tools.toolchain test-component_link-version_object --output $@

$(SPECIAL)/generic.bc $(SPECIAL)/specialized.bc: $(IN)/linked-ir.preopt.bc $(C)/version-object $(SPECIAL_SOURCE)/config.json tools/eval/specialization/source.py
	$(PYTHON) tools/eval/specialization/source.py --tree $(T) --arm $(basename $(notdir $@)) generate

.PHONY: special-control special-source special-prepare special-admit
special-control: $(C)/version-object
	$(PYTHON) tools/eval/specialization/source.py --tree $(T) control
SPECIAL_CODEGEN_OPTIONS ?=
.PHONY: special-codegen-probe
special-codegen-probe: tools $(C)/version-object $(IN)/native.btf $(IN)/native-callable-symbols.txt
	$(PYTHON) tools/eval/specialization/source.py --tree $(T) --config $(SPECIAL_SOURCE)/config-read-method.json --scope read-method-backends $(SPECIAL_CODEGEN_OPTIONS) codegen-probe
special-source: $(SPECIAL)/generic.bc $(SPECIAL)/specialized.bc
$(SPECIAL)/%/package/image.tsv: $(SPECIAL)/%.bc $(IN)/native.vmlinux $(IN)/native.btf $(IN)/native-callable-symbols.txt tools/eval/specialization/source.py runtime/link/source_proposal.py runtime/link/pipeline.py $(wildcard $(C)/*) $(wildcard $(T)/units/*.recipe.json)
	$(PYTHON) tools/eval/specialization/source.py --tree $(T) --arm $* package
special-prepare: $(SPECIAL)/generic/package/image.tsv $(SPECIAL)/specialized/package/image.tsv
special-admit: special-prepare
	$(PYTHON) tools/eval/specialization/source.py --tree $(T) admit

.PHONY: special-preflight special-measure special-summary
special-preflight: special-prepare
	$(PYTHON) tools/eval/specialization/source.py --tree $(T) preflight

# E2 paired boots: generic, specialized and the Native base (the one base).
# Raw evidence stays under T/raw; the paired ratios are printed; SPECIAL_RUN names one cohort.
SPECIAL_RUN ?= measure
special-measure: special-prepare
	$(PYTHON) tools/eval/specialization/measure.py --tree $(T) --run $(SPECIAL_RUN) pairs
special-summary:
	$(PYTHON) tools/eval/specialization/measure.py --tree $(T) --run $(SPECIAL_RUN) summarize

# The fork scope exists for membership, not timing: it gives the fork
# explanation a chain from the compiler instead of a hand list.
SPECIAL_FORK := $(IN)/usecases/fork
.PHONY: special-fork-prepare
special-fork-prepare:
	$(PYTHON) tools/eval/specialization/source.py --tree $(T) --config $(SPECIAL_SOURCE)/config-fork.json \
	  --scope fork --arms fork --arm fork generate
	$(PYTHON) tools/eval/specialization/source.py --tree $(T) --config $(SPECIAL_SOURCE)/config-fork.json \
	  --scope fork --arms fork --arm fork package

# Selection scopes with an unchanged peer: one process in the selected
# cgroup while a peer runs the original path, then one open file.
SPECIAL_SELECTION_RUN ?= selection
.PHONY: special-selection special-selection-summary
special-selection: special-prepare
	$(PYTHON) tools/eval/specialization/measure2.py --tree $(T) --run $(SPECIAL_SELECTION_RUN) pairs
special-selection-summary:
	$(PYTHON) tools/eval/specialization/measure2.py --tree $(T) --run $(SPECIAL_SELECTION_RUN) summarize

# Per file: the assumed file and a file outside the assumption, in one process.
SPECIAL_PERFILE_RUN ?= perfile
.PHONY: special-perfile special-perfile-summary
special-perfile: special-prepare
	$(PYTHON) tools/eval/specialization/measure3.py --tree $(T) --run $(SPECIAL_PERFILE_RUN) pairs
special-perfile-summary:
	$(PYTHON) tools/eval/specialization/measure3.py --tree $(T) --run $(SPECIAL_PERFILE_RUN) summarize

# Image cost, no policy attached: the compiled image against its own Native
# image on the same three workload cases.
SPECIAL_IMAGECOST_RUN ?= imagecost
.PHONY: special-imagecost special-imagecost-summary
special-imagecost:
	$(PYTHON) $(SPECIAL_SOURCE)/measure4.py --tree $(T) --run $(SPECIAL_IMAGECOST_RUN) pairs
special-imagecost-summary:
	$(PYTHON) $(SPECIAL_SOURCE)/measure4.py --tree $(T) --run $(SPECIAL_IMAGECOST_RUN) summarize

# A fresh verifier census reuses the existing lowered corpus. Only Native and
# changed native BTF bindings can precede it; the units target is never run.
.PHONY: verified-inputs verified-package verified-census verified-reload verified-lower
verified-global-tool:
	$(PYTHON) -m tools.toolchain kernel-globals.so --output $(C)/kernel-globals.so

verified-lower: native
	$(UNITS) -j$(JOBS) all

verified-inputs: native $(IN)/native.btf $(IN)/native-sections.tsv $(IN)/exporter/image_export verified-package

# Package the retained compiled corpus without building an image or driver.
verified-package: $(IN)/prepared/pools.json

# Reuse the same retained object preparation for a normal-verifier census
# and a production export refresh; neither traverses the Source units target.
verified-reload: verified-inputs $(IN)/export/manifest.json
# A census that stopped can be finished in its own directory: CENSUS_DIR=<dir>
# with CENSUS_RESUME=1 reruns only the batches whose guest did not return. A
# fresh stamp otherwise, so two censuses never share one evidence tree.
CENSUS_DIR ?=
verified-census: verified-inputs
	@census=$(or $(CENSUS_DIR),$(RAW)/$(if $(CENSUS_PRIVATE_PROTOTYPES),verified-private-prototypes,verified-census)-$$(date -u +%Y%m%dT%H%M%SZ)); \
	$(PYTHON) -m tools.aot.census_export --verify-only $(if $(CENSUS_PRIVATE_PROTOTYPES),--private-prototypes) \
	  $(if $(CENSUS_SYSCALL_LOADER),--syscall-loader) \
	  $(if $(CENSUS_VERIFIER_LOG_LEVEL),--verifier-log-level $(CENSUS_VERIFIER_LOG_LEVEL)) \
	  $(if $(CENSUS_ACCEPTED),--accepted-census $(CENSUS_ACCEPTED) --sample-interval $(or $(CENSUS_SAMPLE_INTERVAL),1)) \
	  $(if $(CENSUS_BATCH_SIZE),--batch-size $(CENSUS_BATCH_SIZE)) \
	  $(if $(CENSUS_RESUME),--resume) \
	  --files $(or $(CENSUS_FILES),$(IN)/prepared/export/files.json) $(if $(CENSUS_FILES),,--constant-pools $(IN)/prepared/pools.json) \
	  --driver $(IN)/exporter/image_export --kernel-image $(IN)/native.bzImage \
	  --run $$census/guests --output $$census \
	  --jobs $(JOBS) --memory-mib $(CENSUS_MEMORY_MIB) --load-jobs $(CENSUS_LOAD_JOBS) \
	  --load-cpu-seconds $(CENSUS_LOAD_CPU_SECONDS) \
	  --native $(IN)/native.o --objtool $(T)/build/tools/objtool/objtool \
	  --config $(T)/kernel.config --source-config $(T)/kernel.config \
	  --baseline-manifest $(IN)/export/manifest.json \
	  $(if $(CENSUS_TIMEOUT),--timeout-seconds $(CENSUS_TIMEOUT),) \
	  $(if $(CENSUS_VERIFIER_INPUTS),--verifier-inputs $(CENSUS_VERIFIER_INPUTS),) \
	  $(if $(PREVIOUS_CENSUS),--previous-census $(PREVIOUS_CENSUS)) && \
	echo "census $$census"

.PHONY: verified-loop-controls verified-worker-controls verified-refusals
verified-memory-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/aot/test_rung.py::test_make_tree_sync_extraction_and_retained_native_inputs
	PYTHONPATH=$(CURDIR) $(PYTHON) -m tools.aot.test_census \
	  --memory-controls $(RAW)/verified-unit-memory-controls-$$(date -u +%Y%m%dT%H%M%SZ)

verified-worker-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/aot/test_export.py::test_export_cli_forwards_inputs_to_shared_guest_transport \
	  tools/aot/test_census.py::test_verify_only_census_reruns_only_the_batches_that_lost_their_guest

# Re-run one retained census batch through the current loader and report how
# many of its planned entries reached a verdict. A batch that lost loads to the
# guest's OOM killer is the case this exists for: CENSUS=<census> BATCH=011.
verified-batch-control: $(IN)/exporter/image_export
	@test -n "$(CENSUS)" && test -n "$(BATCH)" || { echo "set CENSUS=<census dir> BATCH=<label>"; exit 2; }
	$(PYTHON) -m tools.aot.batch_control --census $(CENSUS) --batch $(BATCH) \
	  --memory-mib $(BATCH_MEMORY_MIB) --load-jobs $(BATCH_LOAD_JOBS) \
	  --load-cpu-seconds $(BATCH_LOAD_CPU_SECONDS) \
	  $(if $(BATCH_PLAN),--plan $(BATCH_PLAN)) $(if $(BATCH_BASELINE),--baseline $(BATCH_BASELINE)) \
	  --output $(RAW)/verified-batch-control-$(BATCH)-$$(date -u +%Y%m%dT%H%M%SZ)

.PHONY: verified-aot-lifetime
verified-aot-lifetime: native tools $(IN)/exporter/image_export
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --aot-lifetime --output $(RAW)/verified-aot-lifetime-$$(date -u +%Y%m%dT%H%M%SZ)

verified-loop-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/eval/test_measure.py::Measurement::test_original_definitions_exclude_aliases_and_generated_helpers \
	  tools/eval/test_measure.py::Measurement::test_supplied_rung_image_is_measured_without_rebuilding_its_mechanism \
	  tools/eval/test_measure.py::Measurement::test_unknown_placement_and_receipt_only_function_publication \
	  tools/aot/test_census.py::test_aot_plan_keeps_the_production_target_binding \
	  tools/aot/test_census.py::test_boot_body_and_native_call_survive_packaging \
	  tools/aot/test_census.py::test_retained_package_closes_new_source_providers \
	  tools/aot/test_census.py::test_current_source_results_feed_the_existing_aot_packager \
	  tools/aot/test_census.py::test_source_pass_failure_is_recorded_without_blocking_independent_functions \
	  tools/aot/test_census.py::test_in_place_source_import_refresh_keeps_complete_provider_modules \
	  tools/aot/test_export.py::test_export_cli_forwards_inputs_to_shared_guest_transport \
	  tools/aot/test_rung.py::test_clock_requirement_follows_actual_workload \
	  tools/aot/test_rung.py::test_file_scope_snapshots_surround_publication \
	  tools/aot/test_rung.py::test_make_tree_sync_extraction_and_retained_native_inputs

verified-refusals:
	$(PYTHON) -m tools.eval.refusals --tree $(T) --out $(RAW)/trusted-classes-$$(date -u +%Y%m%dT%H%M%SZ).csv

# Inspect the existing Native storage completer on the retained metadata.
# The detached BTF is diagnostic output; the sole image stays in place.
.PHONY: verified-global-storage
verified-global-storage: $(IN)/native.btf
	$(PYTHON) -m tools.toolchain complete-global-vars --output $(C)/complete-global-vars
	@stamp=$$(date -u +%Y%m%dT%H%M%SZ); \
	$(C)/complete-global-vars $(IN)/native.vmlinux $(IN)/native.btf \
	  $(RAW)/verified-global-storage-$$stamp.btf --retained-storage \
	  --source-storage=$(IN)/linked-ir.bc

.PHONY: verified-storage-controls
verified-package-crash:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --package-crash --output $(RAW)/verified-package-crash-$$(date -u +%Y%m%dT%H%M%SZ)

verified-package-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/aot/test_constant_copy.py::test_kernel_data_keeps_its_binding_through_the_import
	$(PYTHON) -m tools.toolchain census-unit --output $(C)/census-unit

verified-arity-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/aot/test_census.py::test_boot_body_and_native_call_survive_packaging
	$(PYTHON) -m tools.toolchain bpf-codegen --output $(C)/bpf-codegen

verified-storage-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/componentizer/native_set/test_native_memory_contracts.py::test_scalar_fragment_read_contract \
	  tools/aot/test_census.py::test_boot_body_and_native_call_survive_packaging

.PHONY: verified-assembly-controls verified-assembly-templates
verified-assembly-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/eval/test_measure.py::Measurement::test_original_definitions_exclude_aliases_and_generated_helpers
	PYTHONPATH=$(CURDIR) $(PYTHON) tools/componentizer/plan/test_asm_lifter.py

ASSEMBLY_CENSUS ?= $(patsubst %/entries.csv,%,$(lastword $(sort $(wildcard $(RAW)/verified-census-*/entries.csv))))
verified-assembly-templates:
	@out=$(RAW)/verified-assembly-$$(date -u +%Y%m%dT%H%M%SZ); mkdir -p $$out; \
	plugin=$$($(PYTHON) -m tools.toolchain assembly.so) && \
	P_X86_INLINE_MC_REPORT=$$out/inline-mc.json JOBS=$(JOBS) opt-18 \
	  -load-pass-plugin=$$plugin -passes=p-x86-inline-mc-inventory,verify \
	  -disable-output $(IN)/linked-ir.bc && \
	$(PYTHON) -m tools.eval.refusals --tree $(T) --inline-mc-report $$out/inline-mc.json \
	  --census $(ASSEMBLY_CENSUS) --out $$out

.PHONY: measurement-republish
verified-measurement-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/eval/test_measure.py::Measurement::test_verifier_rejection_is_trusted_before_boot_and_backend_failure_is_native \
	  tools/eval/test_measure.py::Measurement::test_build_verdicts_are_published_before_boot_and_survive_boot_failure

verified-measurement: $(IN)/inventory.stamp
	$(MEASUREMENT_COMMAND) --config $(IN)/measurement.json \
	  --verification-census $(or $(CENSUS),$(patsubst %/entries.csv,%,$(lastword $(sort $(wildcard $(RAW)/verified-census-*/entries.csv))))) --out experiments/measure \
	  --raw $(RAW)/measure-verification-$$(date -u +%Y%m%dT%H%M%SZ)

measurement-republish:
	$(MEASUREMENT_COMMAND) --out experiments/measure --republish $(REPUBLISH_REPORTS)

.PHONY: verified-source-controls verified-source-reemit
verified-btf-reader:
	mkdir -p $(T)/build/tools/bpf/bpftool
	$(MAKE) -C $(T)/kernel/tools/bpf/bpftool OUTPUT=$(T)/build/tools/bpf/bpftool/ -j$(JOBS)

verified-source-controls: native tools $(IN)/exporter/image_export verified-btf-reader
	PATH=$(T)/build/tools/bpf/bpftool:$$PATH PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --source-invariants \
	  --output $(RAW)/verified-source-controls-$$(date -u +%Y%m%dT%H%M%SZ)

# Only the final compiler-emission edges changed; retain extraction/lowering.
verified-source-reemit: tools
	$(UNITS) -j$(JOBS) all

.PHONY: verified-prototype-census verified-prototype-controls
verified-prototype-census:
	$(MAKE) -f tools/aot/tree.mk T=$(T) CENSUS_PRIVATE_PROTOTYPES=1 verified-census

verified-prototype-controls: native $(IN)/exporter/image_export
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --private-prototypes \
	  --output $(RAW)/verified-prototype-controls-$$(date -u +%Y%m%dT%H%M%SZ)

# Classify the immutable census before selecting a source-invariant rule.
.PHONY: verified-origins
verified-field-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) tools/componentizer/btf/test_btf_cpp.py

verified-field-input-controls:
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q -n $(JOBS) \
	  tools/componentizer/whole_kernel/test_record_readers.py::test_record_readers
	$(PYTHON) -m tools.toolchain types.so --output $(C)/types.so

verified-field-subset:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --field-group $(FIELD_REPORT) --baseline $(CENSUS) \
	  --output $(RAW)/verified-field-subset-$$(date -u +%Y%m%dT%H%M%SZ)

# One refusal class, measured on its own definitions in seconds: the names
# come from the current census text, not from an older field table.
.PHONY: verified-refusal-class
verified-refusal-class:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --refusal-class $(CENSUS) --refusal-pattern "$(REFUSAL_PATTERN)" \
	  $(if $(REFUSAL_LIMIT),--refusal-limit $(REFUSAL_LIMIT),) \
	  --baseline $(or $(BASELINE_CENSUS),$(CENSUS)) \
	  --output $(RAW)/verified-refusal-class-$(REFUSAL_NAME)-$$(date -u +%Y%m%dT%H%M%SZ)
# One refusal class from the current export manifest, for a tree that has no
# census of its own: the manifest supplies both the selection and the baseline.
.PHONY: verified-manifest-class
verified-manifest-class:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --manifest-class "$(REFUSAL_PATTERN)" \
	  $(if $(REFUSAL_LIMIT),--manifest-limit $(REFUSAL_LIMIT),) \
	  $(if $(GUEST_TIMEOUT),--guest-timeout $(GUEST_TIMEOUT),) \
	  --output $(RAW)/verified-manifest-class-$(REFUSAL_NAME)-$$(date -u +%Y%m%dT%H%M%SZ)


# Whether a verifier verdict reaches a byte of the image: one guest loads each
# verified definition both ways and cmp compares the two JIT images.
.PHONY: verified-jit-tier-bytes
verified-jit-tier-bytes:
	PYTHONPATH=$(CURDIR) $(PYTHON) experiments/verifier/2026-11-08-raise-verified/controls.py \
	  --tree $(T) --jit-tier-bytes $(or $(JIT_BYTES_LIMIT),20) \
	  --output $(RAW)/verified-jit-tier-bytes-$$(date -u +%Y%m%dT%H%M%SZ)

verified-field-origins:
	@out=$(RAW)/verified-fields-$$(date -u +%Y%m%dT%H%M%SZ); mkdir -p $$out; \
	model=$$($(PYTHON) -m tools.toolchain btf-versions) && \
	$$model --field-summary --btf $(IN)/native.btf --elf $(IN)/native.vmlinux --out $$out/btf.json && \
	$(PYTHON) -m tools.eval.whole_image.verifier_diagnostics --census $(CENSUS) \
	  --export-manifest $(IN)/export/manifest.json --btf-report $$out/btf.json --output $$out

verified-origins:
	$(PYTHON) -m tools.eval.whole_image.verifier_diagnostics --census $(CENSUS) \
	  --export-manifest $(IN)/export/manifest.json \
	  --output $(RAW)/verified-origins-$$(date -u +%Y%m%dT%H%M%SZ)

# Focused real-verifier controls share this tree's Native guest and loader.
.PHONY: verified-controls
verified-controls: native $(IN)/exporter/image_export
	PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest tools/aot/test_export.py --guest \
	  --kernel-image $(IN)/native.bzImage \
	  --guest-results $(RAW)/verified-controls-$$(date -u +%Y%m%dT%H%M%SZ) \
	  -k global_argument_context -q

$(IN)/inventory.stamp: $(IN)/source-modules.json $(IN)/linked-ir.bc $(C)/split
	$(PYTHON) -m tools.aot.tree inventory --tree $(T)
	touch $@

$(IN)/export/bound-manifest.json: $(IN)/export/manifest.json $(IN)/native.o $(C)/census-unit tools/aot/capture_sites.py
	$(PYTHON) -m tools.aot.capture_sites --native $(IN)/native.o --prepared $(IN)/prepared \
	  --manifest $(IN)/export/manifest.json --compiler $(C)/census-unit --output $@

$(IN)/export/batches.json: $(IN)/export/manifest.json ;

# The rung's workload binaries come from their own Makefile; a rung whose
# workloads name them boots with them.
$(IN)/measurement.json: $(IN)/export/bound-manifest.json $(IN)/inventory.stamp $(IN)/export/batches.json tools/aot/tree.py $(WORKLOAD)
	$(MAKE) -f runtime/measure/Makefile T=$(T) all
	$(PYTHON) -m tools.aot.tree recipe --tree $(T) --jobs $(JOBS) $(if $(RUNG),--rung $(RUNG),) --workload $(WORKLOAD)
	touch $@

# The AOT image. It is linked again when the Native object, A's objects, the
# configuration, pahole or the link code change; otherwise a boot reuses it
# (audit 2026-11-07 F12, F18). The link uses the tree's pahole, as the Native
# link does.
LINK_CODE := tools/aot/build.py tools/aot/ld.py tools/aot/link.py tools/aot/replace.py tools/aot/elf.py \
  tools/aot/btf.py tools/aot/btf_ids.c tools/aot/x86.py tools/aot/alternatives.py tools/aot/native_sections.py
# The link writes its three products straight into inputs/: one image at any time
# (operator: "任何时候只允许一个镜像和一个底座", "不能有多个编译产物"). The boot is the
# separate B target below; a link that fails to boot is rebuilt in place, and its
# boot log and receipt stay in raw/.
aot: export $(IN)/aot.vmlinux
$(IN)/aot.vmlinux: $(IN)/export/bound-manifest.json $(IN)/native.o $(IN)/native.vmlinux $(T)/kernel.config \
    $(T)/pahole $(LINK_CODE)
	$(PYTHON) -m tools.aot.build --kernel-source $(T)/kernel --work $(T)/build \
	  --inputs $(IN) --config $(T)/kernel.config --manifest $(IN)/export/bound-manifest.json \
	  --pahole scripts/pahole-globals.sh --pahole-binary $(T)/pahole --link-only --jobs $(JOBS)

# B: compare the AOT image's boot with native. A boot is an observation, so
# every request runs it again. The report goes to the configuration's own
# directory in experiments/measure/rungs/<rung>, as isolation publishes.
.PHONY: boot
boot: aot $(IN)/measurement.json
	$(MEASUREMENT_COMMAND) --config $(IN)/measurement.json \
	  $(if $(RUNG),--rung $(RUNG),) --out experiments/measure \
	  --raw $(RAW)/measure-$$(date -u +%Y%m%dT%H%M%SZ)

# CENSUS=<dir or manifest>: the verdict record the live plan names, so no live
# guest re-runs a verification that record already answered. It defaults to the
# tree's own export, whose per-batch tier records are the rung's own; an
# `auto` plan would make every guest pay for the verifier (cont.md, 2026-11-19).
CENSUS ?= $(IN)/export

# The live transaction (docs/measurement.md, number 5): every entry of the image published
# through the component entry points while a workload runs, then restored, on the Native
# kernel (entry link) and the compiled kernel (per-view rule). Needs a measured boot.
.PHONY: live
live: boot
	$(PYTHON) -m tools.aot.tree live-config --tree $(T) $(if $(CENSUS),--census $(CENSUS),)
	$(MEASUREMENT_COMMAND) --config $(IN)/measurement-live.json \
	  $(if $(RUNG),--rung $(RUNG),) --out experiments/measure \
	  --raw $(RAW)/measure-live-$$(date -u +%Y%m%dT%H%M%SZ)

# The live transaction in the image an already-measured boot built, in that
# boot's own raw folder: the same two steps as `live`, without its `boot`
# prerequisite re-booting a tree a caller already booted. It is how a rung gets
# its number 5 inside the one image it built (a rung is one image at a time).
#   make ... live-in-window RUNG=<rung> [RAW_FOLDER=<boot raw>] [CENSUS=...]
RAW_FOLDER ?=
LIVE_IN_WINDOW_ARGS = $(if $(RAW_FOLDER),--raw $(RAW_FOLDER),) $(if $(CENSUS),--census $(CENSUS),) \
	$(if $(VERDICTS),--verdicts $(VERDICTS),) $(if $(VERDICT_FALLBACK),--verdict-fallback $(VERDICT_FALLBACK),) \
	$(if $(RESUME_LIVE),--resume-live,)
.PHONY: live-in-window
live-in-window:
	@test -n "$(RUNG)" || { echo "set RUNG=<configuration> for target live-in-window" >&2; exit 2; }
	$(PYTHON) -m tools.aot.tree live-in-window --tree $(T) --rung $(RUNG) --jobs $(JOBS) \
	  $(LIVE_IN_WINDOW_ARGS) $(FUNCTION_EVENT_ARGS)

# Build a rung once the measurements reading the current image are done. The
# marker is a file, not a job id: the measurements are several jobs, and their
# last one is not known when this is queued.
#   make ... rung-build RUNG=<rung> OUT=<records> WAIT_FOR=<marker> [TIMEOUT=s]
WAIT_FOR ?=
TIMEOUT ?= 0
.PHONY: rung-build
rung-build: image

# The smallest prefix of A's programs whose image fails B: one link and one
# boot per step on the current exports, then the whole image again
# (tools/aot/boot_bisect.py).
.PHONY: bisect
bisect:
	$(PYTHON) tools/aot/boot_bisect.py --tree $(T) --out $(RAW)/bisect-$$(date -u +%Y%m%dT%H%M%SZ)

# Profile the same retained-input link used by ld.py, discarding only the
# diagnostic image bytes. Native/AOT build outputs remain untouched.
.PHONY: profile-link
profile-link:
	mkdir -p $(RAW)/profile-link
	$(PYTHON) -m cProfile -o $(RAW)/profile-link/link.prof -m tools.aot.link \
	  --native $(IN)/native.o --output /dev/null --tiers $(RAW)/profile-link/tiers.csv \
	  --manifest $(IN)/export/bound-manifest.json --btf-image $(IN)/native.vmlinux \
	  --btf-tool $(IN)/btf-ids --x86-decoder $(IN)/native-insn.so
	$(PYTHON) -c 'import pstats,sys; pstats.Stats(sys.argv[1]).strip_dirs().sort_stats("cumulative").print_stats(35)' $(RAW)/profile-link/link.prof

# Focused comparisons use installed tools; baseline precedes their replacement.
.PHONY: percpu-baseline percpu-candidate
percpu-baseline:
	$(PYTHON) -m tools.aot.percpu_compare $(T) baseline
percpu-candidate: tools
	@status=0; \
	  $(PYTHON) -m tools.aot.percpu_compare $(T) candidate || status=1; \
	  PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -q tools/aot/test_census.py -k boot_body_and_native_call_survive_packaging || status=1; \
	  PYTHONPATH=$(CURDIR) $(PYTHON) $$(llvm-config-18 --prefix)/build/utils/lit/lit.py -v tests/compiler/source-address-contracts.test || status=1; \
	  exit $$status

# Run after the final boot, against the very images that were compared there.
.PHONY: percpu-bodies
BODY_COMPARISON ?= $(RAW)/percpu-body-comparison
percpu-bodies:
	$(PYTHON) tools/aot/compare_bodies.py $(IN)/native.vmlinux $(IN)/aot.vmlinux $(IN)/feature-bits.tsv --manifest $(IN)/export/bound-manifest.json --out $(BODY_COMPARISON)

# Regress the observed live caller corruption before the specialization run.
# Neither target selects or changes the shared tree's configuration.
.PHONY: usecase-live-proof usecase-live-controls usecase-headroom usecase-headroom-native usecase-headroom-aot
USECASE_RUN ?= $(RUNG)-$$(date -u +%Y%m%dT%H%M%SZ)
usecase-live-proof usecase-live-controls: native
	$(MAKE) -f runtime/measure/Makefile T=$(T) $(IN)/workloads/entry-branches
	$(PYTHON) experiments/usecases/uc1-specialized/live-crash/run.py --tree $(T) --workers $(JOBS) --out $(RAW)/$@-$(USECASE_RUN) $(if $(filter usecase-live-controls,$@),--controls-only,)

usecase-headroom: aot
	$(MAKE) -f runtime/measure/Makefile T=$(T) all
	$(MAKE) -f tools/aot/tree.mk T=$(T) RUNG=$(RUNG) JOBS=$(JOBS) USECASE_RUN=$(USECASE_RUN) -j2 usecase-headroom-native usecase-headroom-aot

usecase-headroom-native usecase-headroom-aot:
	$(PYTHON) tools/eval/workloads/attribution.py --tree $(T) --out $(RAW)/usecase-headroom/$(USECASE_RUN)/$(patsubst usecase-headroom-%,%,$@) --image $(patsubst usecase-headroom-%,%,$@) --workload pread --count 10000 --samples 36000 --timeout 3600

# Read only the retained pre-rebuild catalog; this does not discover the new image.
.PHONY: components-history-report
components-history-report:
	$(PYTHON) tools/eval/composition/report.py --catalog $(IN)/components/catalog.json.gz --out $(RAW)/component-history-221
