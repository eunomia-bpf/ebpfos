# SPDX-License-Identifier: GPL-2.0-only
# The guest experiment supplies the slot ABI and the retained source units.
here := $(dir $(lastword $(MAKEFILE_LIST)))
lib := .build/toolchain/llvm-bpf
includes := -I$(lib)/libbpf -I$(lib)/uapi -Ikernel/tools/lib -Ikernel/tools/include/uapi -I/usr/include/x86_64-linux-gnu
backend := $(tree)/compiler/bpf-codegen
symbols := $(tree)/compiler/census-unit
ids := $(tree)/compiler/koperation-ids
image := $(tree)/inputs/native.vmlinux
ifndef out
$(error set out to the work directory for this build)
endif
inputs := $(tree)/inputs/prepared/$(provider)/load.bc
bodies := $(body)
name := tcp-reader
ifneq ($(reno),)
name := tcp-reno
inputs += $(foreach id,$(reno),$(tree)/inputs/prepared/$(id)/load.bc)
bodies += tcp_reno_undo_cwnd tcp_reno_cong_avoid tcp_slow_start tcp_cong_avoid_ai
endif

.PHONY: all
all: $(out)/$(name).o $(if $(reno),$(out)/tcp-recovery,$(out)/bound.tmp.o)

$(out):
	mkdir -p $@

# A fresh checkout has no static library until the first runtime build.
# Recovery can be built before the publication fixture or on its own.
$(lib)/libbpf/libbpf.a:
	python3 -m tools.toolchain libbpf

# Emit the ordinary control with the same bindings and backend as the slot.
emit = $(backend) -mtriple=bpf -mcpu=v4 -filetype=obj -stack-size-section \
	--koperation-bindings=$(out)/$(name)-bindings.csv \
	--aot-pool-namespace=$(provider) --source-invariants
$(out)/bound.tmp.o: $(inputs) $(backend) $(image) $(out)/$(name).o
	$(emit) $< -o $@

# Inline the retained bodies so the verifier follows the argument from the
# subsystem context. Do not call the exported native functions as kfuncs.
$(out)/$(name).o: $(inputs) $(here)reader.bpf.c $(here)Makefile $(here)config.json $(backend) $(symbols) $(ids) $(image) $(warning_sites) $(packager) | $(out)
	clang-18 -target bpf -O2 -g -fshort-wchar $(includes) -DSLOT=$(slot) -DREADER=$(body) -DRESULT=$(result) \
		$(if $(second),'-DSECOND=$(second)') \
		$(if $(reno),-DRECOVERY) -emit-llvm -c $(here)reader.bpf.c -o $(@D)/$(name)-slot.bc
	llvm-link-18 --only-needed $(@D)/$(name)-slot.bc $(inputs) -o $(@D)/$(name).bc
ifneq ($(warning_sites),)
	$(packager) --warning-sites $(@D)/$(name).bc $(warning_sites) $(@D)/$(name)-lowered.bc > $(@D)/requests.tsv
endif
	opt-18 -passes=forceattrs,internalize,always-inline,globaldce,verify \
		$(foreach fn,$(bodies),-force-remove-attribute=$(fn):noinline -force-attribute=$(fn):alwaysinline) \
		-internalize-public-api-list=reader_ops,read_socket,undo_window,grow_window,control_ops,hold_window,LICENSE \
		$(@D)/$(name)$(if $(warning_sites),-lowered).bc -o $(@D)/$(name)-body.bc
	$(symbols) --bindings $(@D)/$(name)-body.bc read_socket $(@D)/$(name)-symbols.tsv
	# Linked units repeat the same operation metadata. Keep distinct ID/name pairs.
	LC_ALL=C sort -u -o $(@D)/$(name)-symbols.tsv $(@D)/$(name)-symbols.tsv
	$(ids) $(image) < $(@D)/$(name)-symbols.tsv > $(@D)/$(name)-bindings.csv
	$(emit) $(@D)/$(name)-body.bc -o $@

$(out)/tcp-recovery: $(here)recovery.c $(field_objects) $(lib)/libbpf/libbpf.a $(here)Makefile | $(out)
	$(CC) -O2 -Wall -Wextra -static $(includes) $(if $(field_objects),-I. -DFIELD_REQUESTS) \
		$< $(field_objects) $(lib)/libbpf/libbpf.a -lelf -lz -lzstd -o $@
