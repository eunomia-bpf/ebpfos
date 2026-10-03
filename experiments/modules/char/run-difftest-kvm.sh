#!/bin/sh
# SPDX-License-Identifier: MIT
# Lane M3: differential char run. Publishes the source-derived mem.c provider
# through the live-fd fops route and diffs it against native /dev/{null,zero,
# full} with tools/difftest.
#
# M3_RUN   output dir (default results/m3-char-difftest-<utc>)
# M3_PACKAGE_DIR  generated package dir (e.g. build.py output); takes
#                 provider.bpf.o instead of building the source provider
# M3_PROVIDER_DIR source-provider parent dir (source-provider/char-provider.bpf.o)
# M3_SEED / M3_NOPS   trace parameters
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
RUN=${M3_RUN:-"$ROOT/results/m3-char-difftest-$(date -u +%Y%m%dT%H%M%SZ)"}
BUILD=${M3_BUILD:-"$ROOT/.build/kernel-x86_64"}
SEED=${M3_SEED:-7}
NOPS=${M3_NOPS:-300}
mkdir -p "$RUN"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm

nice -n 10 make -C "$ROOT/kernel" O="$BUILD" headers_install \
    INSTALL_HDR_PATH="$RUN/headers" > "$RUN/headers.log" 2>&1
if [ -n "${M3_PACKAGE_DIR:-}" ]; then
    # Generated package from tools/componentizer/package/build.py: same fops
    # route, provider emitted as provider.bpf.o; records are rebuilt below
    # against the current build's BTF, so only the object is taken here.  The
    # package's method mask is recorded so the coverage guard can bind the
    # manifest claim to what this run actually loaded.
    mkdir -p "$RUN/objects"
    cp "$M3_PACKAGE_DIR/provider.bpf.o" "$RUN/objects/char-provider.bpf.o"
    mask=$(sed -n 's/^#define EBPFOS_PACKAGE_METHOD_MASK \(0x[0-9a-fA-F]*\)ULL.*/\1/p' \
           "$M3_PACKAGE_DIR/method-mask.h")
    test -n "$mask" || { echo "char package: no method mask in $M3_PACKAGE_DIR" >&2; exit 1; }
    printf 'M3_PACKAGE_MASK %s\n' "$mask" > "$RUN/difftest.mask"
elif [ -n "${M3_PROVIDER_DIR:-}" ]; then
    mkdir -p "$RUN/objects"
    cp "$M3_PROVIDER_DIR/source-provider/char-provider.bpf.o" "$RUN/objects/"
    printf 'M3_PACKAGE_MASK source-derived\n' > "$RUN/difftest.mask"
else
    sh "$ROOT/experiments/modules/char/build-source-provider.sh" \
        "$RUN/source-provider" > "$RUN/source-provider.log"
    mkdir -p "$RUN/objects"
    cp "$RUN/source-provider/char-provider.bpf.o" "$RUN/objects/"
    printf 'M3_PACKAGE_MASK source-derived\n' > "$RUN/difftest.mask"
fi
# Records are always regenerated against the current $BUILD vmlinux BTF: the
# effect ids are build-specific, and a stale set binds the wrong kfuncs.
mkdir -p "$RUN/records"
cp "$RUN/objects/char-provider.bpf.o" "$RUN/records/"
"$ROOT/kernel/tools/bpf/bpftool/bpftool" btf dump file "$BUILD/vmlinux" \
    format raw > "$RUN/btf.raw"
python3 "$ROOT/experiments/modules/char/package.py" \
    --objects "$RUN/objects" --output "$RUN/records" --btf "$RUN/btf.raw" \
    > "$RUN/package.log"


FILES=""
for f in char-provider.bpf.o effect-ids.bin provider.descriptor.bin; do
    FILES="$FILES $RUN/records/$f:opt/m3/$f"
done

DIFTTEST_COMPONENT_STD="-std=gnu11" \
DIFTTEST_OUT="$RUN/difftest" \
DIFTTEST_KIND=char \
DIFTTEST_KERNEL="$BUILD/arch/x86/boot/bzImage" \
DIFTTEST_GUEST_STATIC=1 \
DIFTTEST_GUEST_ADAPTER=component \
DIFTTEST_COMPONENT_CFLAGS="-D__EXPORTED_HEADERS__ -DM3_SOURCE_PROVIDER -DM3_PACKAGE_EFFECT_NAMES -I$RUN/records -I$ROOT/tools/difftest -I$ROOT/cmd -I$ROOT/kernel/tools/lib -I$BUILD/tools/bpf/resolve_btfids/libbpf/include -I$RUN/headers/include" \
DIFTTEST_COMPONENT_SRC="$ROOT/experiments/modules/char/difftest-adapter.c $ROOT/cmd/ebpfos-elf.c $ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
DIFTTEST_COMPONENT_LDFLAGS="-lelf -lz -lzstd" \
DIFTTEST_GUEST_FILES="$FILES" \
DIFTTEST_TIMEOUT=180 \
    sh "$ROOT/tools/difftest/kvm-run.sh" char "$SEED" "$NOPS"
