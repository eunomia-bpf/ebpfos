#!/bin/sh
# SPDX-License-Identifier: MIT
# Lane M3 differential net run. Publishes a generated dummy netdev provider
# through the live netdev route and diffs dummy0 driven by the component
# against the native stack, with tools/difftest.
#
# The package's *state* ops (set_mac/set_up/set_promisc/carrier) go through
# dummy's ndo_set_mac_address/ndo_change_carrier/ndo_set_rx_mode_async; the
# data path is real dummy xmit. stats are the engine's own xmit counter, so
# the comparison is relocation-invariant (see tools/difftest/linux_net_adapter.c).
#
# M3_RUN          output dir (default results/contributor-net-difftest-<utc>)
# M3_PACKAGE_DIR  generated package dir (required; e.g. the batch dummy package)
# M3_SEED / M3_NOPS   trace parameters
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
RUN=${M3_RUN:-"$ROOT/results/omp-net-difftest-$(date -u +%Y%m%dT%H%M%SZ)"}
BUILD=${M3_BUILD:-"$ROOT/.build/kernel-x86_64"}
SEED=${M3_SEED:-7}
NOPS=${M3_NOPS:-300}
PKG=${M3_PACKAGE_DIR:?set M3_PACKAGE_DIR to a generated dummy package dir}
mkdir -p "$RUN"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
test -r "$PKG/provider.bpf.o"

nice -n 10 make -C "$ROOT/kernel" O="$BUILD" headers_install \
    INSTALL_HDR_PATH="$RUN/headers" > "$RUN/headers.log" 2>&1

mkdir -p "$RUN/objects" "$RUN/records"
cp "$PKG/provider.bpf.o" "$RUN/objects/dummy-provider.bpf.o"
# Records are always regenerated against the current $BUILD vmlinux BTF: the
# effect ids are build-specific, and a stale set binds the wrong kfuncs.
"$ROOT/kernel/tools/bpf/bpftool/bpftool" btf dump file "$BUILD/vmlinux" \
    format raw > "$RUN/btf.raw"
python3 "$ROOT/experiments/modules/net/package.py" \
    --objects "$RUN/objects" --output "$RUN/records" --btf "$RUN/btf.raw" \
    > "$RUN/package.log"

FILES="$RUN/objects/dummy-provider.bpf.o:opt/m3/dummy-provider.bpf.o"
for f in effect-ids.bin provider.descriptor.bin; do
    FILES="$FILES $RUN/records/$f:opt/m3/$f"
done
FILES="$FILES $BUILD/drivers/net/dummy.ko:dummy.ko"

DIFTTEST_COMPONENT_STD="-std=gnu11" \
DIFTTEST_OUT="$RUN/difftest" \
DIFTTEST_KIND=net \
DIFTTEST_KERNEL="$BUILD/arch/x86/boot/bzImage" \
DIFTTEST_GUEST_STATIC=1 \
DIFTTEST_GUEST_ADAPTER=component \
DIFTTEST_COMPONENT_CFLAGS="-D__EXPORTED_HEADERS__ -DM2_GENERATED_PACKAGE -DM3_PACKAGE_EFFECT_NAMES -DM3_COMPONENT_NET -I$PKG -I$RUN/records -I$ROOT/tools/difftest -I$ROOT/cmd -I$ROOT/kernel/tools/lib -I$BUILD/tools/bpf/resolve_btfids/libbpf/include -I$RUN/headers/include" \
DIFTTEST_COMPONENT_SRC="$ROOT/experiments/modules/net/difftest-adapter.c $ROOT/cmd/ebpfos-elf.c $ROOT/cmd/ebpfos-sha256.c $ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
DIFTTEST_COMPONENT_LDFLAGS="-lelf -lz -lzstd" \
DIFTTEST_GUEST_FILES="$FILES" \
DIFTTEST_INIT_PRE='/bin/busybox insmod /dummy.ko 2>&1 || echo DUMMY_INSMOD_FAIL; /bin/busybox ip link set dummy0 up' \
DIFTTEST_TIMEOUT=180 \
    sh "$ROOT/tools/difftest/kvm-run.sh" net "$SEED" "$NOPS"
