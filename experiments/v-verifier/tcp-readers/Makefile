# SPDX-License-Identifier: GPL-2.0-only
# One prepared unit per invocation. The guest experiment supplies the slot ABI.
here := $(dir $(lastword $(MAKEFILE_LIST)))
lib := .build/toolchain/llvm-bpf
includes := -I$(lib)/libbpf -Ikernel/tools/lib -Ikernel/tools/include/uapi -I/usr/include/x86_64-linux-gnu
backend := $(tree)/compiler/bpf-codegen
unit := $(tree)/inputs/prepared/$(provider)

# Inline the retained body so the verifier follows the argument from the
# subsystem context. Do not call the exported native function as a kfunc.
$(unit)/tcp-reader.o: $(unit)/object-arguments.bc $(here)reader.bpf.c $(here)Makefile $(here)callbacks.py $(backend)
	clang-18 -target bpf -O2 -g -fshort-wchar $(includes) -DSLOT=$(slot) -DREADER=$(body) -DRESULT=$(result) \
		-emit-llvm -c $(here)reader.bpf.c -o $(@D)/tcp-slot.bc
	llvm-link-18 $(@D)/tcp-slot.bc $< -o $(@D)/tcp-reader.bc
	opt-18 -passes=forceattrs,internalize,always-inline,globaldce,verify \
		-force-remove-attribute=$(body):noinline -force-attribute=$(body):alwaysinline \
		-internalize-public-api-list=reader_ops,read_socket,LICENSE \
		$(@D)/tcp-reader.bc -o $(@D)/tcp-body.bc
	$(backend) -mtriple=bpf -mcpu=v4 -filetype=obj -stack-size-section \
		--aot-pool-namespace=$(provider) --source-invariants $(@D)/tcp-body.bc -o $@
