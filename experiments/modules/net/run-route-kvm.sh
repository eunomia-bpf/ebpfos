#!/bin/sh
# SPDX-License-Identifier: MIT
# Four-vCPU KVM regression for the native side of net_device_ops routing.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
RUN=${M2_RUN:-"$ROOT/results/m2-route-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I"$ROOT/kernel/include/uapi" \
    "$ROOT/experiments/modules/net/route-control.c" -o "$RUN/route-control"
cat > "$RUN/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
printf 'M2_ROUTE_BEGIN\n'
uname -a
busybox insmod /dummy.ko
printf 'DUMMY_INSMOD_RC=%s\n' "$?"
/sbin/ip link set dummy0 up
/sbin/ip addr add 192.0.2.1/24 dev dummy0
/sbin/ip route add 198.51.100.0/24 dev dummy0
/bin/route-control dummy0 attach
printf 'ATTACH_RC=%s\n' "$?"
busybox ping -I dummy0 -c 5 -W 1 198.51.100.2
printf 'DUMMY_PING_RC=%s\n' "$?"
/bin/route-control dummy0 stats
/bin/route-control dummy0 quiesce
/bin/route-control dummy0 switch
/bin/route-control dummy0 resume
busybox ping -I dummy0 -c 5 -W 1 198.51.100.2
printf 'DUMMY_PING_AFTER_SWITCH_RC=%s\n' "$?"
/bin/route-control dummy0 stats
/bin/route-control dummy0 detach
printf 'DETACH_RC=%s\n' "$?"
printf 'DUMMY_TX_PACKETS=%s\n' "$(cat /sys/class/net/dummy0/statistics/tx_packets)"
printf 'M2_ROUTE_END\n'
/exit
INIT
chmod +x "$RUN/init"
M2_RUN="$RUN" M2_EXTRA_BIN="$RUN/route-control" M2_INIT_SCRIPT="$RUN/init" \
    M2_ASSERT_NATIVE=0 sh "$ROOT/experiments/modules/net/run-native-kvm.sh"
grep -q '^M2_ROUTE_END' "$RUN/guest.log"
grep -q '^ATTACH_RC=0' "$RUN/guest.log"
grep -q '^DETACH_RC=0' "$RUN/guest.log"
grep -q '^DUMMY_TX_PACKETS=10' "$RUN/guest.log"
