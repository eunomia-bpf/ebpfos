#!/bin/sh
# Host input for the PostgreSQL guest arm with version r4 (coordinator,
# 2026-11-25): the frozen kernel is built without CONFIG_QUOTA, so an image
# with the project or quota feature refuses a writable mount there (job 1600,
# "The kernel was not built with CONFIG_QUOTA and CONFIG_QFMT_V2"). This image
# leaves both features off and marks the directories with inheritable inode
# flags instead: EXT4_NODUMP_FL (0x40) on relation directories, EXT4_UNRM_FL
# (0x2) on WAL directories, beside EXT4_EXTENTS_FL (0x80000). Same 512-block
# stripe and directory names as prepare-disk.sh.
set -eu
out=${1:?output image}
size=${2:-8G}
truncate -s "$size" "$out"
mkfs.ext4 -q -F -O ^project,^quota -E stride=512,stripe_width=512 -L mballoc-pg "$out"
debugfs -w "$out" <<D
mkdir policy-rel
mkdir policy-wal
mkdir original-rel
mkdir original-wal
set_inode_field policy-rel flags 0x00080040
set_inode_field original-rel flags 0x00080040
set_inode_field policy-wal flags 0x00080002
set_inode_field original-wal flags 0x00080002
D
e2fsck -fn "$out"
dumpe2fs -h "$out" 2>/dev/null | grep -E "features|RAID"
