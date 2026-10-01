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
busybox mount -t tmpfs tmpfs /run
mkdir -p /run/netns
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
busybox insmod /veth.ko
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
/sbin/ip netns exec left /bin/route-control ve0 attach
/sbin/ip netns exec left busybox ping -c 10 -W 1 10.18.0.2
printf 'VETH_ROUTED_PING_RC=%s\n' "$?"
/sbin/ip netns exec left /bin/route-control ve0 stats
/sbin/ip netns exec left /bin/route-control ve0 detach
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
grep -q '^VETH_ROUTED_PING_RC=0' "$RUN/guest.log"
