# SPDX-License-Identifier: GPL-2.0-only
set -eu
exec 2>/output/launch.err
echo 1 > /proc/sys/net/core/bpf_jit_kallsyms
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/
b=/bin/busybox
$b cat /sys/kernel/notes > /output/kernel.notes
/usr/bin/python3.12 -c 'from pathlib import Path
if Path("/output/kernel.notes").read_bytes() != Path("/expected.notes").read_bytes():
    raise SystemExit("kernel notes differ from the checked executable")'
$b mount -t bpf bpf /sys/fs/bpf
$b mkdir -p /trace /mnt
$b mount -t tracefs none /trace
# Keep the first 1 KiB superblock readable but omit the rest of its 4 KiB block.
$b dd if=/dev/vda of=/prefix bs=1024 count=2
$b losetup -r /dev/loop0 /prefix
$b cat /sys/block/loop0/size > /output/sectors
cd /trace
echo 0 > tracing_on
echo 'p:lifes/start ext4_fill_super sb=%di:x64' > kprobe_events
echo 'r:lifes/finish ext4_fill_super rc=$retval:s32' >> kprobe_events
echo 'r:lifes/got __ext4_sb_bread_gfp bh=$retval:x64' >> kprobe_events
echo 'p:lifes/resize sb_set_blocksize sb=%di:x64 size=%si:u32' >> kprobe_events
echo 'p:lifes/put ext4_put_super sb=%di:x64' >> kprobe_events
echo 'r:lifes/done ext4_put_super' >> kprobe_events
echo 'p:lifes/initial ext4_fill_super+0x3ae sbi=%r14:x64 bh=%r13:x64 data=%cx:x64 es=+104(%r14):x64 held=+96(%r14):x64' >> kprobe_events
echo 'p:lifes/retry ext4_fill_super+0x993 sbi=%r14:x64 es=+104(%r14):x64 held=+96(%r14):x64 bh=%r13:x64' >> kprobe_events
echo 'p:lifes/reload ext4_fill_super+0x9c4 sbi=%r14:x64 bh=%r13:x64 data=%ax:x64 es=+104(%r14):x64 held=+96(%r14):x64' >> kprobe_events
echo 'p:lifes/installed ext4_fill_super+0x528 sbi=%r14:x64 es=+104(%r14):x64 held=+96(%r14):x64' >> kprobe_events
echo 'p:lifes/reject ext4_fill_super+0x430 bh=%di:x64' >> kprobe_events
echo 'p:lifes/replace ext4_fill_super+0x927 bh=%di:x64' >> kprobe_events
echo 'p:lifes/unload ext4_put_super+0x2ea bh=%di:x64 sbi=+856(%r14):x64' >> kprobe_events
echo 'p:lifes/clear_info ext4_put_super+0x2fa sbi=+856(%r14):x64' >> kprobe_events
echo 'p:lifes/reader_arg ext4_fill_super+0x1103 sb=%bx:x64 sbi=+856(%bx):x64 arg=%di:x64' >> kprobe_events
# Observe the return. The call instruction itself must be available for redirection.
echo 'p:lifes/result ext4_fill_super+0x111c option=%ax:x64' >> kprobe_events
echo 'p:lifes/abort_mount ext4_fill_super+0x7f1 bh=%di:x64' >> kprobe_events
# Match each release argument to the allocation. Read only the parent field.
echo 'p:lifes/attached ext4_fill_super+0x82 sb=%bx:x64 sbi=+856(%bx):x64 object=%r15:x64' >> kprobe_events
echo 'p:lifes/fail_clear ext4_fill_super+0x832 sb=%bx:x64 sbi=+856(%bx):x64' >> kprobe_events
echo 'p:lifes/fail_free ext4_fill_super+0x891 sb=%bx:x64 sbi=+856(%bx):x64 object=%di:x64' >> kprobe_events
echo 'p:lifes/put_free ext4_put_super+0x329 sb=%r14:x64 sbi=+856(%r14):x64 object=%di:x64' >> kprobe_events
echo 'p:lifes/alloc_size ext4_fill_super+0x33 sb=%bx:x64 bytes=%dx:u64' >> kprobe_events
echo 'p:lifes/alloc_result ext4_fill_super+0x38 sb=%bx:x64 object=%ax:x64' >> kprobe_events
for spec in block_bitmap:9:ax inode_bitmap:10:ax inode_table:10:ax free_group_clusters:13:dx free_inodes_count:13:dx itable_unused_count:13:dx; do
    name=${spec%%:*}
    rest=${spec#*:}
    reg=${rest#*:}
    echo "p:lifes/desc_$name ext4_$name+${rest%:*} sb=%di:x64 object=%$reg:x64 sbi=+856(%di):x64 width=+0(%$reg):u64" >> kprobe_events
done
# This image inlines descriptor reads in group initialization.
echo 'p:lifes/group_block ext4_group_desc_init+0x23f sb=%bx:x64 object=%cx:x64 sbi=+856(%bx):x64 width=+0(%cx):u64' >> kprobe_events
echo 'p:lifes/group_bitmap ext4_group_desc_init+0x2d4 sb=%bx:x64 object=%ax:x64 sbi=+856(%bx):x64 width=+0(%ax):u64' >> kprobe_events
echo 'p:lifes/group_table ext4_group_desc_init+0x36c sb=%bx:x64 object=%ax:x64 sbi=+856(%bx):x64 width=+0(%ax):u64' >> kprobe_events
echo 1 > events/lifes/enable
ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }

exercise() {
    prefix=/output/$1
    ebpfos list > "$prefix.list"
    native=$($b awk '$3=="ext4_has_journal_option" {print $1}' /proc/kallsyms)
    test -n "$native"
    body=$($b printf '%x' "$((0x$native + 3))")
    set -- -e "mem:0x$body:x"
    echo "$body" > "$prefix.sites"
    if [ "$prefix" = /output/active ]; then
        jit=$(/usr/bin/python3.12 -c '
import json
from pathlib import Path
from runtime.measure.host_contention import guest_program_snapshot
active, = json.loads(Path("/output/active.list").read_text())
member, = active["kernel"]["members"]
snapshot = guest_program_snapshot(member["program_id"], jit_details=True)
program, = snapshot["programs"]
entry, = program["jited_ksyms"]
Path("/output/program.json").write_text(json.dumps(dict(id=program["id"], entry=entry)))
print(format(entry, "x"))')
        set -- "$@" -e "mem:0x$jit:x"
        echo "$jit" >> "$prefix.sites"
    fi
    echo > trace
    echo 1 > tracing_on
    if $b mount -t ext4 -o ro,sb=2 /dev/vda /mnt 2> "$prefix.invalid"; then exit 1; fi
    if $b mount -t ext4 -o ro /dev/loop0 /mnt 2> "$prefix.short"; then exit 1; fi
    /perf record -q -a -g -c 1 -o "$prefix.data" "$@" -- $b sh -ec '
        if /bin/busybox mount -t ext4 -o ro,noload,commit=10 /dev/vda /mnt; then exit 1; fi
        /bin/busybox mount -t ext4 -o ro,noload /dev/vda /mnt
    '
    $b umount /mnt
    echo 0 > tracing_on
    $b cat trace > "$prefix.trace"
    /perf script -i "$prefix.data" > "$prefix.samples"
}
exercise before
ebpfos publish /reader --policy safe --library /libcomponent.so --scope global > /output/publish.json
exercise active
ebpfos rollback > /output/rollback
exercise after
$b losetup -d /dev/loop0
$b cat kprobe_profile > /output/profile
