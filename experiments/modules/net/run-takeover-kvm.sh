#!/bin/sh
# SPDX-License-Identifier: MIT
# Real 4-vCPU KVM route/provider/fault-rollback oracle for dummy.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M2_BUILD:-"$ROOT/.build/kernel-x86_64"}
KERNEL_SOURCE=${M2_KERNEL_SOURCE:-"$ROOT/kernel"}
VMLINUX=${M2_VMLINUX:-"$BUILD/vmlinux"}
RUN=${M2_RUN:-"$ROOT/results/m2-takeover-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/objects" "$RUN/records" "$RUN/overlay/bin" "$RUN/overlay/opt/m2"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
nice -n 10 make -C "$KERNEL_SOURCE" O="$BUILD" headers_install \
    INSTALL_HDR_PATH="$RUN/headers" > "$RUN/headers.log" 2>&1
"$ROOT/kernel/tools/bpf/bpftool/bpftool" btf dump file "$VMLINUX" \
    format raw > "$RUN/btf.raw"
BPF_INCLUDE="-I$BUILD/tools/bpf/resolve_btfids/libbpf/include"
if [ -n "${M2_GENERATED_PACKAGE_DIR:-}" ]; then
    cp "$M2_GENERATED_PACKAGE_DIR/provider.bpf.o" \
        "$RUN/objects/dummy-provider.bpf.o"
    cp "$M2_GENERATED_PACKAGE_DIR/provider.descriptor.bin" "$RUN/records/"
    python3 "$ROOT/tools/componentizer/package/rebind.py" \
        --object "$RUN/objects/dummy-provider.bpf.o" \
        --btf "$RUN/btf.raw" --out "$RUN/records" > "$RUN/rebind.log"
    SOURCE_DEFINE="-DM2_SOURCE_PROVIDER -DM2_GENERATED_PACKAGE -I$RUN/records -I$M2_GENERATED_PACKAGE_DIR"
elif [ "${M2_SOURCE_PROVIDER:-0}" = 1 ]; then
    sh "$ROOT/experiments/modules/net/build-source-provider.sh" \
        "$RUN/source-provider" > "$RUN/source-provider.log"
    cp "$RUN/source-provider/dummy-provider.bpf.o" \
        "$RUN/objects/dummy-provider.bpf.o"
    SOURCE_FLAG=--source
    SOURCE_DEFINE=-DM2_SOURCE_PROVIDER
else
    clang -target bpf -O2 -g -D__TARGET_ARCH_x86 $BPF_INCLUDE \
        -I"$ROOT/kernel/tools/lib" -I/usr/include/x86_64-linux-gnu \
        -Wall -Wextra -Werror -c \
        "$ROOT/experiments/modules/net/dummy-provider.bpf.c" \
        -o "$RUN/objects/dummy-provider.bpf.o"
    SOURCE_FLAG=
    SOURCE_DEFINE=
fi
if [ -z "${M2_GENERATED_PACKAGE_DIR:-}" ]; then
    python3 "$ROOT/experiments/modules/net/package.py" \
        --objects "$RUN/objects" --output "$RUN/records" --btf "$RUN/btf.raw" \
        $SOURCE_FLAG > "$RUN/package.log"
    SOURCE_DEFINE="$SOURCE_DEFINE -DM2_PACKAGE_EFFECT_NAMES -I$RUN/records"
fi
if [ "${M2_STRUCTOPS_BENCH:-0}" = 1 ]; then
    SOURCE_DEFINE="$SOURCE_DEFINE -DEBPFOS_STRUCTOPS_BENCH -I$ROOT/runtime/structops-eval"
fi
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    $SOURCE_DEFINE \
    -I"$ROOT/cmd" -I"$RUN/headers/include" \
    -I"$ROOT/kernel/tools/lib" $BPF_INCLUDE \
    "$ROOT/experiments/modules/net/oracle.c" \
    "$ROOT/cmd/ebpfos-elf.c" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
    -lelf -lz -lzstd -o "$RUN/overlay/bin/m2-oracle"
cp "$RUN/objects/"*.bpf.o "$RUN/records/"* "$RUN/overlay/opt/m2/"
cat > "$RUN/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
printf 'M2_TAKEOVER_BEGIN\n'
uname -a
busybox insmod /dummy.ko
printf 'DUMMY_INSMOD_RC=%s\n' "$?"
/sbin/ip link set dummy0 up
/sbin/ip addr add 192.0.2.1/24 dev dummy0
/sbin/ip route add 198.51.100.0/24 dev dummy0
/bin/m2-oracle
status=$?
printf 'M2_ORACLE_RC=%s\n' "$status"
busybox sleep 1
/exit "$status"
INIT
chmod +x "$RUN/init"
M2_RUN="$RUN" M2_BUILD="$BUILD" M2_EXTRA_TREE="$RUN/overlay" \
    M2_INIT_SCRIPT="$RUN/init" M2_ASSERT_NATIVE=0 \
    sh "$ROOT/experiments/modules/net/run-native-kvm.sh"
grep -q '^M2_STOCK_VERIFIER_PASS' "$RUN/guest.log"
grep -q '^M2_ORACLE_PASS' "$RUN/guest.log"
grep -q '^M2_ORACLE_RC=0' "$RUN/guest.log"
