# Standalone only: no root build target includes this file.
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
.PHONY: state-reader
state-reader: $(BUILD)/state-contract
$(BUILD)/state-contract: tools/componentizer/effects/state_contract.cpp tools/componentizer/effects/build-state-contract.sh $(wildcard tools/componentizer/effects/*.h)
	mkdir -p $(BUILD)
	LIBBPF_A="$(LIBBPF_A)" sh -c '. "$$0"; compiler_command "$$@"' "$(CURDIR)/tools/componentizer/effects/build-state-contract.sh" "$@"
