#!/bin/sh
# SPDX-License-Identifier: MIT
# Real 4-vCPU KVM route/provider/fault-rollback oracle for veth.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M2_BUILD:-"$ROOT/.build/kernel-x86_64"}
KERNEL_SOURCE=${M2_KERNEL_SOURCE:-"$ROOT/kernel"}
VMLINUX=${M2_VMLINUX:-"$BUILD/vmlinux"}
RUN=${M2_RUN:-"$ROOT/results/m2-takeover-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/objects" "$RUN/records" "$RUN/overlay/bin" "$RUN/overlay/opt/m2"
if [ "${M2_GRO_ON:-0}" = 1 ]; then touch "$RUN/overlay/opt/m2/gro-on"; fi
if [ "${M2_XDP_ON:-0}" = 1 ]; then touch "$RUN/overlay/opt/m2/xdp-on"; fi
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
nice -n 10 make -C "$KERNEL_SOURCE" O="$BUILD" headers_install \
    INSTALL_HDR_PATH="$RUN/headers" > "$RUN/headers.log" 2>&1
"$ROOT/kernel/tools/bpf/bpftool/bpftool" btf dump file "$VMLINUX" \
    format raw > "$RUN/btf.raw"
BPF_INCLUDE="-I$BUILD/tools/bpf/resolve_btfids/libbpf/include"
if [ -n "${M2_GENERATED_PACKAGE_DIR:-}" ]; then
    cp "$M2_GENERATED_PACKAGE_DIR/provider.bpf.o" \
        "$RUN/objects/veth-provider.bpf.o"
    cp "$M2_GENERATED_PACKAGE_DIR/provider.descriptor.bin" "$RUN/records/"
    python3 "$ROOT/tools/componentizer/package/rebind.py" \
        --object "$RUN/objects/veth-provider.bpf.o" \
        --btf "$RUN/btf.raw" --out "$RUN/records" > "$RUN/rebind.log"
    SOURCE_DEFINE="-DM2_VETH_SOURCE -DM2_GENERATED_PACKAGE -I$RUN/records -I$M2_GENERATED_PACKAGE_DIR"
elif [ "${M2_VETH_SOURCE:-0}" = 1 ]; then
    sh "$ROOT/experiments/modules/net/build-veth-source-provider.sh" \
        "$RUN/source-provider" > "$RUN/source-provider.log"
    cp "$RUN/source-provider/veth-provider.bpf.o" \
        "$RUN/objects/veth-provider.bpf.o"
    PACKAGE_FLAG=--veth-source
    SOURCE_DEFINE=-DM2_VETH_SOURCE
else
    clang -target bpf -O2 -g -D__TARGET_ARCH_x86 $BPF_INCLUDE \
        -I"$ROOT/kernel/tools/lib" -I/usr/include/x86_64-linux-gnu \
        -Wall -Wextra -Werror -c \
        "$ROOT/experiments/modules/net/veth-provider.bpf.c" \
        -o "$RUN/objects/veth-provider.bpf.o"
    PACKAGE_FLAG=--veth
    SOURCE_DEFINE=
fi
if [ "${M2_XDP_ON:-0}" = 1 ]; then
    clang -target bpf -O2 -g -Wall -Wextra -Werror -c \
        "$ROOT/experiments/modules/net/xdp-pass.bpf.c" \
        -o "$RUN/overlay/opt/m2/xdp-pass.bpf.o"
fi
if [ -z "${M2_GENERATED_PACKAGE_DIR:-}" ]; then
    python3 "$ROOT/experiments/modules/net/package.py" \
        --objects "$RUN/objects" --output "$RUN/records" --btf "$RUN/btf.raw" \
        "$PACKAGE_FLAG" > "$RUN/package.log"
    SOURCE_DEFINE="$SOURCE_DEFINE -DM2_PACKAGE_EFFECT_NAMES -I$RUN/records"
fi
GRO_DEFINE=
if [ "${M2_GRO_ON:-0}" = 1 ] || [ "${M2_XDP_ON:-0}" = 1 ]; then
    GRO_DEFINE=-DM2_VETH_NATIVE_HANDLE
fi
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ -DM2_VETH \
    $GRO_DEFINE $SOURCE_DEFINE \
    -I"$ROOT/cmd" -I"$RUN/headers/include" \
    -I"$ROOT/kernel/tools/lib" $BPF_INCLUDE \
    "$ROOT/experiments/modules/net/oracle.c" \
    "$ROOT/cmd/ebpfos-elf.c" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
    -lelf -lz -lzstd -o "$RUN/overlay/bin/m2-oracle"
cc -O2 -static -Wall -Wextra -Werror \
    "$ROOT/experiments/modules/net/set-gro.c" \
    -o "$RUN/overlay/bin/set-gro"
cp "$RUN/objects/"*.bpf.o "$RUN/records/"* "$RUN/overlay/opt/m2/"
cat > "$RUN/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox mount -t tmpfs tmpfs /run
mkdir -p /run/netns
printf 'M2_TAKEOVER_BEGIN\n'
uname -a
busybox insmod /veth.ko
printf 'VETH_INSMOD_RC=%s\n' "$?"
/sbin/ip netns add left
/sbin/ip netns add right
/sbin/ip link add ve0 type veth peer name ve1
/sbin/ip link set ve0 netns left
/sbin/ip link set ve1 netns right
/sbin/ip -n left addr add 10.18.0.1/24 dev ve0
/sbin/ip -n right addr add 10.18.0.2/24 dev ve1
/sbin/ip -n left link set lo up
/sbin/ip -n right link set lo up
/sbin/ip -n left link set ve0 up
/sbin/ip -n right link set ve1 up
if [ -f /opt/m2/gro-on ]; then
    /sbin/ip netns exec right /bin/set-gro ve1 on
    printf 'VETH_GRO_ON_RC=%s\n' "$?"
else
    /sbin/ip netns exec right /bin/set-gro ve1 off
    printf 'VETH_GRO_OFF_RC=%s\n' "$?"
fi
if [ -f /opt/m2/xdp-on ]; then
    /sbin/ip netns exec right /sbin/ip link set dev ve1 xdp obj /opt/m2/xdp-pass.bpf.o sec xdp
    printf 'VETH_XDP_ON_RC=%s\n' "$?"
fi
/sbin/ip netns exec left busybox ping -I ve0 -c 1 -W 1 10.18.0.2 >/dev/null 2>&1
/sbin/ip netns exec left /bin/m2-oracle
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
if [ "${M2_GRO_ON:-0}" = 1 ]; then
    grep -q '^VETH_GRO_ON_RC=0' "$RUN/guest.log"
else
    grep -q '^VETH_GRO_OFF_RC=0' "$RUN/guest.log"
fi
if [ "${M2_XDP_ON:-0}" = 1 ]; then
    grep -q '^VETH_XDP_ON_RC=0' "$RUN/guest.log"
fi
grep -q '^M2_ORACLE_PASS' "$RUN/guest.log"
grep -q '^M2_ORACLE_RC=0' "$RUN/guest.log"
