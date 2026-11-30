#!/bin/sh
# 01cbebb42070 ("namespace: rework connected mounts") reproducer: the patch's
# own cycle, judged by its own item (9) -- "rmdir of P's mountpoint from the
# parent, then the child exits, then the device must be free and LOOP_CLR_FD
# must release the file".
#
# Frozen text keeps an unmounted mount attached to its parent (mnt_stuck_children,
# fs/mount.h:100, walked by cleanup_mnt, fs/namespace.c:1306), so the loop
# device's backing file stays referenced once the namespace is gone and
# LOOP_CLR_FD cannot release it. With the fix the mount is disconnected and a
# marker is left behind, so the device frees itself.
#
# Runs as root in one mount namespace (the guest's container hook), using only
# busybox applets: mount, unshare, truncate, mke2fs, losetup, rmdir.
#
# Exit 0 = the device was released (frozen text, cycle formed).
# Exit 1 = the detach was refused (fixed text). 2 = still attached, no error
#          reported. 3 = setup failure, which proves nothing.
set -u
bb=/bin/busybox
x=/x
$bb mount --make-rprivate / 2>/dev/null
$bb mkdir -p "$x" || exit 3
$bb mkdir -p /tmp || exit 3
rm -f "$x/.dev"
$bb truncate -s 8M "$x/img" || exit 3
/kst/mkfs.ext4 -q -F "$x/img" >/dev/null 2>&1 || exit 3

$bb unshare -m sh -c '
  # Attach the loop device before /x is covered: the backing file is the
  # outer /x/img, and the tmpfs is what must then pin the device.
  /bin/busybox mkdir -p /x/mp || exit 1
  dev=$(/bin/busybox losetup -f) || exit 1
  [ -e "$dev" ] || /bin/busybox mknod "$dev" b 7 "${dev#/dev/loop}" 2>/dev/null
  /bin/busybox losetup "$dev" /x/img || exit 1
  /bin/busybox mount -t tmpfs tmpfs /x || exit 1
  /bin/busybox mkdir -p /x/mp || exit 1
  /bin/busybox mount "$dev" /x/mp || exit 1
  echo "$dev" > /x/.dev
  /bin/busybox sleep 300
' &
child=$!
i=0
while [ ! -s "$x/.dev" ] && [ $i -lt 100 ]; do $bb sleep 0.1; i=$((i+1)); done
dev=$($bb cat "$x/.dev" 2>/dev/null)
[ -n "$dev" ] || { echo "RESULT loop_cycle setup-failed no-device"; exit 3; }

# rmdir of P's mountpoint from the parent; then the child exits.
$bb rmdir "$x/mp" 2>/dev/null
$bb kill -TERM "$child" 2>/dev/null
wait "$child" 2>/dev/null
$bb sleep 0.2

# The device must be free and LOOP_CLR_FD must release the file.
err=$($bb losetup -d "$dev" 2>&1)
case $? in
0)
	echo "RESULT loop_cycle released device=$dev"
	exit 0 ;;
*)
	echo "RESULT loop_cycle still-attached device=$dev why=$err"
	if $bb losetup -a | $bb grep -q "^$dev"; then
		exit 1
	fi
	exit 2 ;;
esac