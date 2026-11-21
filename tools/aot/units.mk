# Source units in one persistent build tree, with make's own dependency rules
# (docs/design/engineering.md, "Three minutes from edit to boot").
#
#   make -f tools/aot/units.mk T=<tree> tools
#   make -f tools/aot/units.mk T=<tree> extract
#   make -f tools/aot/units.mk T=<tree> -j16
#
# T/inputs is the Native build (Kbuild in T/build). Extraction keeps every
# unchanged unit file and time. A unit is lowered again only when its own
# source or a stage's own compiler tool is newer than its result. Its source
# carries the debug types it uses, so a kernel type change reaches exactly the units
# that use that type. Outputs that come out byte-identical keep their time.

PYTHON ?= python3
JOBS ?= $(shell getconf _NPROCESSORS_ONLN)
# Re-enter make with an explicit bound: assigning MAKEFLAGS inside a
# makefile does not shrink the current make's command-line job pool. The
# recursive level receives that bound as JOBS, so it keeps it instead of
# scanning every unit's recorded peak a second time.
ifeq ($(_UNIT_MEMORY_LEVEL),$(MAKELEVEL))
override UNIT_JOBS := $(JOBS)
else
override UNIT_JOBS := $(shell $(PYTHON) -m tools.common --memory-jobs $(JOBS) --memory-root $(T)/units)
endif
ifneq ($(_UNIT_MEMORY_LEVEL),$(MAKELEVEL))
.DEFAULT_GOAL := all
override _UNIT_MEMORY_GOALS := $(if $(MAKECMDGOALS),$(MAKECMDGOALS),all)
.PHONY: $(_UNIT_MEMORY_GOALS) _unit_memory_dispatch
$(_UNIT_MEMORY_GOALS): _unit_memory_dispatch ;
_unit_memory_dispatch:
	+$(MAKE) $(foreach file,$(MAKEFILE_LIST),-f $(file)) -j$(UNIT_JOBS) \
	  JOBS=$(UNIT_JOBS) _UNIT_MEMORY_LEVEL=$(shell expr $(MAKELEVEL) + 1) $(_UNIT_MEMORY_GOALS)
else
C := $(T)/compiler
NATIVE := $(T)/inputs/native.vmlinux
# What a lowering stage actually reads out of the base image, as facts that
# change only when the fact does. `native.btf` holds the image's .BTF bytes and
# is replaced only when they differ; the sections table is write_if_changed; the
# feature table and per-CPU layout are their own tables. A verifier edit
# relinks the image and changes none of them, so it re-lowers no unit
# (operator, 2026-11-18: "verifier 要确保不允许重新编译").
BASE_FACTS := $(T)/inputs/native.btf $(T)/inputs/native-sections.tsv $(T)/inputs/percpu-layout.tsv
# BASE_FACTS names this fact, and this file is also run on its own
# (`make -f units.mk all`), where tree.mk's rule for it is not loaded. Without
# a rule here make reported "No rule to make target .../native-sections.tsv,
# needed by .../units/stages.mk" (jobs 1795 and 1796, 2026-11-20) whenever a
# Native relink made the fact stale. The recipe is the same one tree.mk uses.
$(T)/inputs/native-sections.tsv: $(T)/inputs/native.o tools/aot/tree.py $(T)/compiler/types.so
	$(PYTHON) -m tools.aot.tree sections --tree $(T)
$(T)/compiler/types.so: tools/componentizer/btf/btf_model.cpp tools/toolchain/targets.cmake
	mkdir -p $(T)/compiler
	$(PYTHON) -m tools.toolchain types.so --output $@
MODULES := $(T)/inputs/source-modules.json
# The assembler selects alternatives from the native image's captured features.
FEATURES := $(wildcard $(T)/inputs/feature-bits.tsv)
# The types stage imports readonly readers from the reduced Native IR.
READERS := $(wildcard $(T)/inputs/native-readers.bc)
CONFIG := $(wildcard $(T)/kernel.config)
SOURCES = $(wildcard $(T)/src/*.bc)
RESULTS = $(patsubst $(T)/src/%.bc,$(T)/units/%/result.json,$(SOURCES))

.PHONY: all tools extract
all: $(T)/units/compilation.json

tools:
	$(PYTHON) -m tools.aot.lower_unit --tools --compiler $(C) --native $(NATIVE)

extract: $(T)/src/index.json

$(T)/src/index.json: $(T)/inputs/linked-ir.bc $(MODULES) $(C)/units
	$(PYTHON) -m tools.aot.extract_units --jobs $(JOBS) --tree $(T) --units-tool $(C)/units --native $(NATIVE) --modules $(MODULES)
	touch $@

# Each included edge watches only its previous bitcode and its own plugins.
# The recipe files change only when that stage's command changes.
# The recipes carry each stage's environment, read from the Native image's
# link record and feature table.
# Tool installation and explicit extraction do not consume the stage graph.
# Remaking its include would otherwise extract the whole Source just to
# install tools after a Native change. Actual unit goals still refresh it.
ifneq ($(strip $(filter-out tools extract,$(or $(MAKECMDGOALS),all))),)
$(T)/units/stages.mk: tools/aot/lower_unit.py tools/aot/lower_stage.py tools/eval/whole_image/run.py runtime/link/pipeline.py \
     $(FEATURES) $(READERS) $(T)/src/index.json
	# BASE_FACTS is NOT a prerequisite here, for the same reason link.json is
	# not: the stage EDGES read those facts (make_rules names them on the
	# edges they affect), but this file only writes the rule text, and the
	# facts are rewritten by the very stages this file describes. Naming them
	# made stages.mk stale the moment a build regenerated native.btf or
	# percpu-layout.tsv: its recipe re-ran, make restarted, and the 37k-unit
	# re-walk deadlocked on the jobserver (jobs 1797 and 1798, 2026-11-20 --
	# measured: stages.mk 1795199845 while native.btf 1795203851 and
	# percpu-layout.tsv 1795203828 were newer and were its prerequisites).
	# link.json is NOT a prerequisite: make-rules never reads it - each recipe
	# carries the environment the stage runs with, which lower_stage derives from
	# the base - and the link regenerates link.json, so naming it made the chain
	# circular: package link -> link.json newer -> stages.mk stale -> make
	# restarts -> all -> link -> link.json. Job 845 cycled 139 times that way.
	$(PYTHON) -m tools.aot.lower_unit --make-rules $(T) --compiler $(C) --native $(NATIVE)
	# No touch: write_if_changed moves the mtime exactly when the content
	# changed. This rule depends on src/index.json, which extract touches on
	# every pass, and make restarts when an included makefile's mtime moves, so
	# an unconditional touch looped for ever (regenerate, touch, restart,
	# extract, touch index, regenerate). A restart still happens exactly when
	# the rules really changed, which is now the only time the mtime moves.

include $(T)/units/stages.mk

# Extraction can add or retire sources while make remakes stages.mk. Its
# generic rules may stay byte-identical, so make need not restart parsing.
# Expand the active result set after that extraction, when updating this goal.
$(T)/units/compilation.json: $$(RESULTS) $(T)/src/index.json
	$(PYTHON) -m tools.aot.lower_unit --collect $(T)/units --sources $(T)/src --native $(NATIVE)
endif
endif
