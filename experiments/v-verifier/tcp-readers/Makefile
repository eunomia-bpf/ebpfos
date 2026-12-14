# SPDX-License-Identifier: GPL-2.0-only
# Run from the project root with PREPARED pointing at the shared prepared units.
here := $(dir $(lastword $(MAKEFILE_LIST)))
lib := .build/toolchain/llvm-bpf
backend := $(PREPARED)/../../compiler/bpf-codegen
includes := -I$(lib)/libbpf -I$(lib)/uapi -Ikernel/tools/lib \
	-Ikernel/tools/include/uapi -Ikernel/include/uapi -I/usr/include/x86_64-linux-gnu

# Use the same input IR as the ordinary entry, resolved by source symbol.
define callback
target := $(PREPARED)/$(call unit,$(1))/tcp-reader.o
targets := $$(targets) $$(target)
$$(target): slot := $(2)
$$(target): body := $(1)
$$(target): result := $(3)
endef
unit = $(shell jq -er '.units.$(1)[0]' $(PREPARED)/source-providers.json)
$(eval $(call callback,tcp_reno_ssthresh,ssthresh,__u32))
$(eval $(call callback,tcp_reno_undo_cwnd,undo_cwnd,__u32))
$(eval $(call callback,cubictcp_recalc_ssthresh,ssthresh,__u32))
$(eval $(call callback,cubictcp_cwnd_event_tx_start,cwnd_event_tx_start,void))
$(eval $(call callback,cubictcp_init,init,void))

.PHONY: all
all: $(targets) $(lib)/bin/native_call_check

# Inline the retained body so the verifier follows the argument from the
# subsystem context. Do not call the exported native function as a kfunc.
$(PREPARED)/%/tcp-reader.o: $(PREPARED)/%/object-arguments.bc $(here)reader.bpf.c $(here)Makefile $(backend)
	clang-18 -target bpf -O2 -g -fshort-wchar $(includes) -DSLOT=$(slot) -DREADER=$(body) -DRESULT=$(result) \
		-emit-llvm -c $(here)reader.bpf.c -o $(@D)/tcp-slot.bc
	llvm-link-18 $(@D)/tcp-slot.bc $< -o $(@D)/tcp-reader.bc
	opt-18 -passes=forceattrs,internalize,always-inline,globaldce,verify \
		-force-remove-attribute=$(body):noinline -force-attribute=$(body):alwaysinline \
		-internalize-public-api-list=reader_ops,read_socket,LICENSE \
		$(@D)/tcp-reader.bc -o $(@D)/tcp-body.bc
	$(backend) -mtriple=bpf -mcpu=v4 -filetype=obj -stack-size-section \
		--aot-pool-namespace=$* --source-invariants $(@D)/tcp-body.bc -o $@

$(lib)/bin/native_call_check: runtime/tests/native_call_check.c $(lib)/libbpf/libbpf.a
	$(CC) -O2 -static $(includes) $^ -lelf -lz -lzstd -o $@
