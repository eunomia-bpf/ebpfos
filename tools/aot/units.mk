# Source units in one persistent build tree, with make's own dependency rules
# (docs/design/engineering.md, "Three minutes from edit to boot").
#
#   make -f tools/aot/units.mk T=<tree> tools
#   make -f tools/aot/units.mk T=<tree> extract
#   make -f tools/aot/units.mk T=<tree> -j16
#
# T/inputs is the Native build (Kbuild in T/build). Extraction keeps every
# unchanged unit file and time. A unit is lowered again only when its own
# source or a compiler tool is newer than its result: a unit's source carries
# the debug types it uses, so a kernel type change reaches exactly the units
# that use that type. Outputs that come out byte-identical keep their time.

PYTHON ?= python3
C := $(T)/compiler
NATIVE := $(T)/inputs/native.vmlinux
MODULES := $(T)/inputs/source-modules.json
TOOLS := $(wildcard $(C)/*.so) $(C)/bpf-codegen
# The assembler selects alternatives from the native image's captured features.
FEATURES := $(wildcard $(T)/inputs/feature-bits.tsv)
# Lowering records Native BTF type IDs (ebpfos.btf.pointee), so a unit
# depends on the Native BTF section; tree.mk replaces it only when it changes.
NATIVE_BTF := $(wildcard $(T)/inputs/native.btf)
SOURCES := $(wildcard $(T)/src/*.bc)
RESULTS := $(patsubst $(T)/src/%.bc,$(T)/units/%/result.json,$(SOURCES))

ifeq ($(T),)
$(error set T to the build tree)
endif

.PHONY: all tools extract
all: $(T)/units/compilation.json

tools:
	$(PYTHON) -m tools.aot.lower_unit --tools --compiler $(C) --native $(NATIVE)

extract: $(T)/src/index.json

$(T)/src/index.json: $(T)/inputs/linked-ir.bc $(MODULES) $(C)/units
	$(PYTHON) -m tools.aot.extract_units --tree $(T) --units-tool $(C)/units --native $(NATIVE) --modules $(MODULES)
	touch $@

$(T)/units/%/result.json: $(T)/src/%.bc $(TOOLS) $(FEATURES) $(NATIVE_BTF)
	@$(PYTHON) -m tools.aot.lower_unit --compiler $(C) --native $(NATIVE) --source $< --unit $(@D)

$(T)/units/compilation.json: $(RESULTS) $(T)/src/index.json
	$(PYTHON) -m tools.aot.lower_unit --collect $(T)/units --sources $(T)/src --native $(NATIVE)
