# Standalone only: no root build target includes this file.
CXX = clang++-18
LLVM_CONFIG = llvm-config-18
BUILD = ../.build/verifier
CPPFLAGS = $(shell $(LLVM_CONFIG) --cxxflags)
LDLIBS = $(shell $(LLVM_CONFIG) --ldflags --system-libs --libs core irreader analysis mc mcparser native bitwriter transformutils)
.PHONY: all test
all: $(BUILD)/offline
$(BUILD)/offline: offline.cpp $(wildcard tools/componentizer/effects/*.h) $(wildcard ../tools/componentizer/plan/*.h)
	mkdir -p $(BUILD)
	$(CXX) -O2 $(CPPFLAGS) -std=c++17 -Wno-unused-function -MMD -MP -MF $(BUILD)/offline.d $< $(LDLIBS) -o $@
test: all
	python3 test_offline.py --binary $(BUILD)/offline --out $(BUILD)/tests

-include $(BUILD)/offline.d
