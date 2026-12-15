# SPDX-License-Identifier: GPL-2.0-only
set -eu
b=/bin/busybox
if [ "$1" = cgroup ]; then
    echo $$> /sys/fs/cgroup/inside/cgroup.procs
fi
echo $$
$b cat /proc/self/cgroup
$b sync
$b umount /mnt
$b mount -t ext4 /dev/vda /mnt
exec /work
