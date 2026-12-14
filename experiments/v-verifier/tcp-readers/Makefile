# SPDX-License-Identifier: GPL-2.0-only
# Run from the project root with PREPARED pointing at the shared prepared units.
here := $(dir $(lastword $(MAKEFILE_LIST)))
lib := .build/toolchain/llvm-bpf
includes := -I$(lib)/libbpf -I$(lib)/uapi -Ikernel/tools/lib \
	-Ikernel/tools/include/uapi -Ikernel/include/uapi -I/usr/include/x86_64-linux-gnu
readers := $(PREPARED)/0_25838 $(PREPARED)/0_27348

.PHONY: all
all: $(addsuffix /tcp-reader.o,$(readers)) $(lib)/bin/native_call_check

$(PREPARED)/0_25838/tcp-reader.o: slot := ssthresh
$(PREPARED)/0_27348/tcp-reader.o: slot := undo_cwnd

# Inline the retained body so the verifier follows the argument from the
# subsystem context. Do not call the exported native function as a kfunc.
$(PREPARED)/%/tcp-reader.o: $(PREPARED)/%/source.bc $(here)reader.bpf.c $(here)Makefile
	clang-18 -target bpf -O2 -g -fshort-wchar $(includes) -DSLOT=$(slot) -DREADER=tcp_reno_$(slot) \
		-emit-llvm -c $(here)reader.bpf.c -o $(@D)/tcp-slot.bc
	llvm-link-18 $(@D)/tcp-slot.bc $< -o $(@D)/tcp-reader.bc
	opt-18 -passes=forceattrs,internalize,always-inline,globaldce,verify \
		-force-remove-attribute=noinline -force-attribute=tcp_reno_$(slot):alwaysinline \
		-internalize-public-api-list=reader_ops,read_socket,LICENSE \
		$(@D)/tcp-reader.bc -o $(@D)/tcp-body.bc
	llc-18 -mcpu=v4 -filetype=obj $(@D)/tcp-body.bc -o $@

$(lib)/bin/native_call_check: runtime/tests/native_call_check.c $(lib)/libbpf/libbpf.a
	$(CC) -O2 -static $(includes) $^ -lelf -lz -lzstd -o $@
