#!/bin/sh
# Host input for the PostgreSQL guest arm: one ext4 image with the project
# feature and a 512-block stripe, holding empty tablespace and WAL
# directories. Project 1 marks relation directories and project 2 WAL
# directories, both with PROJINHERIT so files created beneath inherit the
# class. The policy and original arms carry the same marks; only the
# cgroup in which the version is published differs between them.
set -eu
out=${1:?output image}
size=${2:-8G}
truncate -s "$size" "$out"
mkfs.ext4 -q -F -O project -E stride=512,stripe_width=512 -L mballoc-pg "$out"
debugfs -w "$out" <<D
mkdir policy-rel
mkdir policy-wal
mkdir original-rel
mkdir original-wal
set_inode_field policy-rel projid 1
set_inode_field original-rel projid 1
set_inode_field policy-wal projid 2
set_inode_field original-wal projid 2
set_inode_field policy-rel flags 0x20080000
set_inode_field original-rel flags 0x20080000
set_inode_field policy-wal flags 0x20080000
set_inode_field original-wal flags 0x20080000
D
e2fsck -fn "$out"
