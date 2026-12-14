# SPDX-License-Identifier: GPL-2.0-only
# Run from the project root with PREPARED pointing at the shared prepared units.
here := $(dir $(lastword $(MAKEFILE_LIST)))
lib := .build/toolchain/llvm-bpf
includes := -I$(lib)/libbpf -I$(lib)/uapi -Ikernel/tools/lib \
	-Ikernel/tools/include/uapi -Ikernel/include/uapi -I/usr/include/x86_64-linux-gnu
# Unit numbers identify this retained input set only. The slot signatures
# are the one-argument methods of struct tcp_congestion_ops.
define callback
targets += $(PREPARED)/0_$(1)/tcp-reader.o
$(PREPARED)/0_$(1)/tcp-reader.o: slot := $(2)
$(PREPARED)/0_$(1)/tcp-reader.o: body := $(3)
$(PREPARED)/0_$(1)/tcp-reader.o: result := $(4)
endef
$(eval $(call callback,25838,ssthresh,tcp_reno_ssthresh,__u32))
$(eval $(call callback,27348,undo_cwnd,tcp_reno_undo_cwnd,__u32))
$(eval $(call callback,24974,ssthresh,cubictcp_recalc_ssthresh,__u32))
$(eval $(call callback,24378,cwnd_event_tx_start,cubictcp_cwnd_event_tx_start,void))
$(eval $(call callback,24679,init,cubictcp_init,void))

.PHONY: all
all: $(targets) $(lib)/bin/native_call_check

# Inline the retained body so the verifier follows the argument from the
# subsystem context. Do not call the exported native function as a kfunc.
$(PREPARED)/%/tcp-reader.o: $(PREPARED)/%/source.bc $(here)reader.bpf.c $(here)Makefile
	clang-18 -target bpf -O2 -g -fshort-wchar $(includes) -DSLOT=$(slot) -DREADER=$(body) -DRESULT=$(result) \
		-emit-llvm -c $(here)reader.bpf.c -o $(@D)/tcp-slot.bc
	llvm-link-18 $(@D)/tcp-slot.bc $< -o $(@D)/tcp-reader.bc
	opt-18 -passes=forceattrs,internalize,always-inline,globaldce,verify \
		-force-remove-attribute=$(body):noinline -force-attribute=$(body):alwaysinline \
		-internalize-public-api-list=reader_ops,read_socket,LICENSE \
		$(@D)/tcp-reader.bc -o $(@D)/tcp-body.bc
	llc-18 -mcpu=v4 -filetype=obj $(@D)/tcp-body.bc -o $@

$(lib)/bin/native_call_check: runtime/tests/native_call_check.c $(lib)/libbpf/libbpf.a
	$(CC) -O2 -static $(includes) $^ -lelf -lz -lzstd -o $@
