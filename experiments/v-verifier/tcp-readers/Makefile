# SPDX-License-Identifier: GPL-2.0-only
# The guest experiment supplies the slot ABI and the retained source units.
here := $(dir $(lastword $(MAKEFILE_LIST)))
lib := .build/toolchain/llvm-bpf
includes := -I$(lib)/libbpf -I$(lib)/uapi -Ikernel/tools/lib -Ikernel/tools/include/uapi -I/usr/include/x86_64-linux-gnu
backend := $(tree)/compiler/bpf-codegen
symbols := $(tree)/compiler/census-unit
ids := $(tree)/compiler/koperation-ids
image := $(tree)/inputs/native.vmlinux
unit := $(tree)/inputs/prepared/$(provider)
inputs := $(unit)/object-arguments.bc
bodies := $(body)
name := tcp-reader
ifneq ($(undo),)
name := tcp-recovery
inputs += $(tree)/inputs/prepared/$(undo)/object-arguments.bc
bodies += tcp_reno_undo_cwnd
ifneq ($(growth),)
name := tcp-reno
inputs += $(foreach id,$(growth),$(tree)/inputs/prepared/$(id)/object-arguments.bc)
bodies += tcp_reno_cong_avoid tcp_slow_start tcp_cong_avoid_ai
endif
endif

.PHONY: all
all: $(unit)/$(name).o $(if $(growth),$(lib)/bin/tcp-recovery) $(if $(undo),,$(unit)/bound.tmp.o)

# Use the ordinary prepared entry for the publication control. If it needs
# emitting, use the same operation bindings and backend as the slot.
emit = $(backend) -mtriple=bpf -mcpu=v4 -filetype=obj -stack-size-section \
	--koperation-bindings=$(unit)/$(name)-bindings.csv \
	--aot-pool-namespace=$(provider) --source-invariants
$(unit)/bound.tmp.o: $(unit)/object-arguments.bc $(backend) $(image) | $(unit)/$(name).o
	$(emit) $< -o $@

# Inline the retained bodies so the verifier follows the argument from the
# subsystem context. Do not call the exported native functions as kfuncs.
$(unit)/$(name).o: $(inputs) $(here)reader.bpf.c $(here)Makefile $(here)config.json $(backend) $(symbols) $(ids) $(image)
	clang-18 -target bpf -O2 -g -fshort-wchar $(includes) -DSLOT=$(slot) -DREADER=$(body) -DRESULT=$(result) \
		$(if $(second),'-DSECOND=$(second)') \
		$(if $(undo),-DRECOVERY) $(if $(growth),-DGROWTH) -emit-llvm -c $(here)reader.bpf.c -o $(@D)/$(name)-slot.bc
	llvm-link-18 --only-needed $(@D)/$(name)-slot.bc $(inputs) -o $(@D)/$(name).bc
	opt-18 -passes=forceattrs,internalize,always-inline,globaldce,verify \
		$(foreach fn,$(bodies),-force-remove-attribute=$(fn):noinline -force-attribute=$(fn):alwaysinline) \
		-internalize-public-api-list=reader_ops,read_socket,undo_window,grow_window,LICENSE \
		$(@D)/$(name).bc -o $(@D)/$(name)-body.bc
	$(symbols) --bindings $(@D)/$(name)-body.bc read_socket $(@D)/$(name)-symbols.tsv
	# Linked units repeat the same operation metadata. Keep distinct ID/name pairs.
	LC_ALL=C sort -u -o $(@D)/$(name)-symbols.tsv $(@D)/$(name)-symbols.tsv
	$(ids) $(image) < $(@D)/$(name)-symbols.tsv > $(@D)/$(name)-bindings.csv
	$(emit) $(@D)/$(name)-body.bc -o $@

$(lib)/bin/tcp-recovery: $(here)recovery.c $(lib)/libbpf/libbpf.a $(here)Makefile
	$(CC) -O2 -Wall -Wextra -static $(includes) $< $(lib)/libbpf/libbpf.a -lelf -lz -lzstd -o $@
