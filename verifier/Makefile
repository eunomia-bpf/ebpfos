# Standalone only: no root build target includes this file.
VERIFIER_ROOT := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
CXX = clang++-18
LLVM_CONFIG = llvm-config-18
BUILD = ../.build/verifier
CPPFLAGS = $(shell $(LLVM_CONFIG) --cxxflags)
LDLIBS = $(shell $(LLVM_CONFIG) --ldflags --system-libs --libs core irreader analysis mc mcparser native bitwriter transformutils)
.PHONY: all
all: $(BUILD)/offline
$(BUILD)/offline: offline.cpp $(wildcard tools/componentizer/effects/*.h) $(wildcard ../tools/componentizer/plan/*.h)
	mkdir -p $(BUILD)
	$(CXX) -O2 $(CPPFLAGS) -std=c++17 -Wno-unused-function -MMD -MP -MF $(BUILD)/offline.d $< $(LDLIBS) -o $@
-include $(BUILD)/offline.d

# Explicit standalone reader; never included by the product toolchain.
$(BUILD)/derived-obligations: tools/componentizer/effects/derived_obligations.cpp tools/componentizer/effects/build-derived-obligations.sh
	mkdir -p $(BUILD)
	sh -c '. "$$0"; compiler_command "$$@"' "$(CURDIR)/tools/componentizer/effects/build-derived-obligations.sh" "$@"
-include $(BUILD)/derived-obligations.d

.PHONY: state-reader
state-reader: $(BUILD)/state-contract
$(BUILD)/state-contract: tools/componentizer/effects/state_contract.cpp tools/componentizer/effects/build-state-contract.sh $(wildcard tools/componentizer/effects/*.h)
	mkdir -p $(BUILD)
	LIBBPF_A="$(LIBBPF_A)" sh -c '. "$$0"; compiler_command "$$@"' "$(CURDIR)/tools/componentizer/effects/build-state-contract.sh" "$@"

.PHONY: enum-types
enum-types: $(BUILD)/enum-types
$(BUILD)/enum-types: enum_types.cpp ../tools/componentizer/component_link/unit_types.h
	mkdir -p $(BUILD)
	$(CXX) -O2 $(CPPFLAGS) -std=c++17 -Wno-unused-function -MMD -MP -MF $(BUILD)/enum-types.d $< $(LDLIBS) -o $@
-include $(BUILD)/enum-types.d

PYTHON ?= python3
OUT ?= $(VERIFIER_ROOT)/../results
# Explicit manual obligation-report dependencies; no product target includes them.
.PHONY: obligation-tools
obligation-tools: $(BUILD)/source-effects $(BUILD)/contract/contract
$(BUILD)/source-effects: tools/componentizer/effects/source_effects.cpp tools/componentizer/effects/build.sh $(wildcard tools/componentizer/effects/*.h)
	mkdir -p $(BUILD)
	sh -c '. "$$0"; compiler_command "$$@"' "$(CURDIR)/tools/componentizer/effects/build.sh" "$@"
$(BUILD)/contract/contract: tools/componentizer/effects/contract.cpp $(wildcard tools/componentizer/effects/*.h)
	mkdir -p $(BUILD)/contract
	$(CXX) -O2 $(CPPFLAGS) -std=c++17 $< $(LDLIBS) -o $@

.PHONY: effects-config-controls
effects-config-controls:
	$(PYTHON) $(VERIFIER_ROOT)tools/componentizer/effects/test_contracts.py --reader record-only \
	  --out "$(OUT)/effects-config-controls" --configuration-only

# Manual host controls against existing reader binaries; no build dependencies.
LOADER_CONTROLS_OUT ?= $(OUT)/loader-obligations/controls
.PHONY: loader-obligation-controls
loader-obligation-controls:
	$(PYTHON) $(VERIFIER_ROOT)tools/componentizer/effects/test_loader.py \
	  --reader "$(abspath $(BUILD)/source-effects)" --checker "$(abspath $(BUILD)/contract/contract)" \
	  --out "$(LOADER_CONTROLS_OUT)"
