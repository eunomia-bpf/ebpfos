# SPDX-License-Identifier: GPL-2.0-only
# Reuse the configured kernel tree for userspace workload products.
ROOT := $(abspath $(dir $(realpath $(lastword $(MAKEFILE_LIST))))/../..)
OUT := $(T)/inputs/workloads
.PHONY: all
all: $(OUT)/low-level $(OUT)/native-subsystems
$(OUT)/low-level: $(ROOT)/runtime/measure/low_level_workload.c $(ROOT)/runtime/measure/read_bytes.h
	mkdir -p $(OUT)
	$(CC) -O2 -static $< -o $@

# The BPF subsystem and full configuration workloads run the same controller
# the kernel BPF check uses; the rung's workload names it /native-subsystems.
$(OUT)/native-subsystems: $(ROOT)/runtime/measure/native_subsystems.c
	mkdir -p $(OUT)
	$(CC) -O2 -static -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ $< -o $@

# The existing instruction-encoding control also runs unchanged in KVM.
$(OUT)/entry-branches: $(ROOT)/tools/componentizer/component_link/test_native_entry_slots.cpp $(ROOT)/tools/componentizer/component_link/native_entry_slots.h $(ROOT)/kernel/kernel/ebpfos/entry_slot_instruction.h
	mkdir -p $(OUT)
	clang++-18 -std=c++17 -O2 -static $< -o $@

# The composition observations: a descriptor crossing processes and a read
# outstanding across a switched window. One small controller, no wrappers.
$(OUT)/compose-state: $(ROOT)/experiments/usecases/component-composition/state.c
	mkdir -p $(OUT)
	$(CC) -O2 -static -Wall -Wextra -Werror $< -o $@

# A byte-addressable file the two processes can both read through the same
# inode while the kernel changes beneath them.
$(OUT)/shared.dat:
	mkdir -p $(OUT)
	printf 'abcdefghijklmnop' > $@

# E7 uses the producer's userspace headers and libbpf, with its existing
# workload/controller source. The disk is a reusable fixture, not a build tree.
SDK := $(T)/toolchain/llvm-bpf
E7 := $(OUT)/e7
.PHONY: e7-assets
e7-assets: $(E7)/scanner $(E7)/lower.img
$(E7)/scanner: $(ROOT)/experiments/usecases/uc2-agent-self-change/e7-fileattr/workload.c $(ROOT)/runtime/link/kernel_rule.c $(ROOT)/runtime/link/cgroup_rule.c $(wildcard $(ROOT)/runtime/link/*.h) $(SDK)/libbpf/libbpf.a $(ROOT)/runtime/measure/Makefile
	mkdir -p $(E7)
	clang-18 -O2 -static -Wall -Wextra -Werror -D__force= -I$(ROOT) -I$(SDK)/uapi -I$(T)/kernel/tools/include/uapi -I$(T)/kernel/include/uapi -I$(T)/kernel/tools/lib $(filter %.c,$^) $(SDK)/libbpf/libbpf.a -lelf -lz -lzstd -o $@
$(E7)/lower.img:
	mkdir -p $(E7)
	truncate -s 64M $@
	mkfs.ext4 -q -F $@

# E4 keeps fio's upstream make tree and immutable data fixture in this same
# configuration tree. Its workload configuration is the only URL/size source.
E4 := $(OUT)/e4
.PHONY: e4-assets
e4-assets: $(E4)/controller $(E4)/fio $(E4)/disk.raw
$(E4)/controller: $(ROOT)/experiments/usecases/uc1-specialized/e4-policy/workload.c $(ROOT)/runtime/measure/Makefile
	mkdir -p $(E4)
	clang-18 -O2 -static $< -o $@
$(E4)/fio.tar.gz: $(ROOT)/experiments/usecases/uc1-specialized/e4-policy/config.json
	mkdir -p $(E4)
	python3 -c 'import json,sys,urllib.request; urllib.request.urlretrieve(json.load(open(sys.argv[1]))['"'"'fio_url'"'"'],sys.argv[2])' '$(ROOT)/experiments/usecases/uc1-specialized/e4-policy/config.json' '$@'
$(E4)/fio-source.stamp: $(E4)/fio.tar.gz
	mkdir -p $(E4)/fio-source
	tar -xzf $< --strip-components=1 -C $(E4)/fio-source
	touch $@
$(E4)/fio-configured.stamp: $(E4)/fio-source.stamp $(T)/kernel.config $(ROOT)/runtime/measure/Makefile
	cd $(E4)/fio-source && ./configure > ../fio-configure.log
	python3 -c 'from pathlib import Path; from tools.aot.outputs import write_if_changed; import sys; p=Path(sys.argv[1]); enabled='"'"'CONFIG_TIMERFD=y'"'"' in Path(sys.argv[2]).read_text().splitlines(); [(write_if_changed(p/n,'"'"''"'"'.join(line for line in (p/n).read_text().splitlines(True) if enabled or '"'"'CONFIG_HAVE_TIMERFD_CREATE'"'"' not in line))) for n in ['"'"'config-host.h'"'"','"'"'config-host.mak'"'"']]' '$(E4)/fio-source' '$(T)/kernel.config'
	touch $@
$(E4)/fio: $(E4)/fio-configured.stamp
	$(MAKE) -C $(E4)/fio-source fio
	cmp -s $(E4)/fio-source/fio $@ || cp $(E4)/fio-source/fio $@
$(E4)/filesystem/payload: $(ROOT)/experiments/usecases/uc1-specialized/e4-policy/config.json
	mkdir -p $(E4)/filesystem
	python3 -c 'import json,sys; stream=open(sys.argv[2],'"'"'wb'"'"'); block=bytes([90])*1048576; [stream.write(block) for _ in range(json.load(open(sys.argv[1]))['"'"'file_mib'"'"'])]; stream.close()' '$(ROOT)/experiments/usecases/uc1-specialized/e4-policy/config.json' '$@'
$(E4)/disk.raw: $(E4)/filesystem/payload
	truncate -s 320M $@
	mkfs.ext4 -q -F -d $(E4)/filesystem $@

# Current private-holder regression inputs share the configuration tree.
MINIMAL_HOLDERS := $(OUT)/minimal-holders
SYSCALL_FIXTURE ?= $(MINIMAL_HOLDERS)/syscalls
.PHONY: minimal-holder-assets syscall-assets
minimal-holder-assets: $(MINIMAL_HOLDERS)/native $(MINIMAL_HOLDERS)/source.bc $(MINIMAL_HOLDERS)/reader
$(MINIMAL_HOLDERS)/native: $(ROOT)/runtime/tests/minimal_components_source.c $(ROOT)/runtime/tests/minimal_functions.h
	mkdir -p $(MINIMAL_HOLDERS)
	clang-18 -O1 -g -static -DPOINTER_HOLDERS $< -o $@
$(MINIMAL_HOLDERS)/source.bc: $(ROOT)/runtime/tests/minimal_components_source.c $(ROOT)/runtime/tests/minimal_functions.h
	mkdir -p $(MINIMAL_HOLDERS)
	clang-18 -O1 -g -emit-llvm -c -DSOURCE_IR -DPOINTER_HOLDERS $< -o $@
$(MINIMAL_HOLDERS)/reader: $(T)/compiler/link-units
	mkdir -p $(MINIMAL_HOLDERS)
	python3 -c 'from pathlib import Path; from tools.aot.outputs import point; import sys; point(Path(sys.argv[1]),sys.argv[2])' '$@' '$<'
syscall-assets: $(SYSCALL_FIXTURE)/native $(SYSCALL_FIXTURE)/source.bc $(SYSCALL_FIXTURE)/extra.bc
$(SYSCALL_FIXTURE)/extra.o: $(SYSCALL_FIXTURE)/extra.c
	clang-18 -O1 -g -mcmodel=large -fno-pie -c $< -o $@
$(SYSCALL_FIXTURE)/extra.bc: $(SYSCALL_FIXTURE)/extra.c
	clang-18 -O1 -g -mcmodel=large -emit-llvm -c $< -o $@
$(SYSCALL_FIXTURE)/native.o: $(SYSCALL_FIXTURE)/source.c
	clang-18 -O1 -g -mcmodel=small -fno-pie -c $< -o $@
$(SYSCALL_FIXTURE)/native: $(SYSCALL_FIXTURE)/native.o $(SYSCALL_FIXTURE)/extra.o
	ld.lld-18 -e caller $^ -o $@
$(SYSCALL_FIXTURE)/source.bc: $(SYSCALL_FIXTURE)/source.c
	clang-18 -O1 -g -mcmodel=small -emit-llvm -c $< -o $@

# Two container scopes share the same ext4 lower pages through each version.
SCOPE := $(OUT)/per-scope
.PHONY: scope-assets
scope-assets: $(SCOPE)/probe $(SCOPE)/lower.img
$(SCOPE)/probe: $(ROOT)/runtime/tests/image_canary_probe.c $(ROOT)/runtime/measure/Makefile
	mkdir -p $(SCOPE)
	clang-18 -O2 -static -Wall -Wextra -Werror $< -o $@
$(SCOPE)/filesystem/data/shared: $(ROOT)/runtime/measure/Makefile
	mkdir -p $(dir $@)
	python3 -c 'from pathlib import Path; import sys; Path(sys.argv[1]).write_bytes(bytes(97+i%23 for i in range(8192)))' '$@'
$(SCOPE)/lower.img: $(SCOPE)/filesystem/data/shared
	truncate -s 64M $@
	mkfs.ext4 -q -F -d $(SCOPE)/filesystem $@
