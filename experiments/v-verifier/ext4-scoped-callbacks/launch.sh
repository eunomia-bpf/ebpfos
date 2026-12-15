# SPDX-License-Identifier: GPL-2.0-only
set -eu
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1
b=/bin/busybox
$b mount -t bpf bpf /sys/fs/bpf
echo 1 > /proc/sys/net/core/bpf_jit_kallsyms
$b mkdir -p /mnt /sys/fs/cgroup
$b mount -t cgroup2 none /sys/fs/cgroup
$b mkdir /sys/fs/cgroup/inside
$b mount -t ext4 /dev/vda /mnt
ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }

measure() {
    phase=$1
    prefix=/output/$phase
    ebpfos list > "$prefix.list"
    $b grep -E '(ext4_buffer_uptodate|ext4_es_is_delayed|ext4_can_extents_be_merged)' /proc/kallsyms > "$prefix.syms"
    for control in ext4_buffer_uptodate:3 ext4_can_extents_be_merged:5; do
        window=$prefix-${control%%:*}
        set --
        for spec in ext4_es_is_delayed:4 "$control"; do
            name=${spec%:*}
            offset=${spec#*:}
            addr=$($b awk -v n="$name" '$3==n {print $1}' "$prefix.syms")
            test -n "$addr"
            native=$($b printf '%x' "$((0x$addr + offset))")
            set -- "$@" -e "mem:0x$native:x"
            jit=$($b awk -v n="$name" '$3 ~ ("^bpf_prog_.*_" n "$") {print $1}' "$prefix.syms")
            case "$phase" in
                before|after) jit= ;;
                *) test -n "$jit" ;;
            esac
            if [ -n "$jit" ]; then
                if [ "$name" = ext4_es_is_delayed ]; then
                    jit=$($b printf '%x' "$((0x$jit + 12))")
                fi
                set -- "$@" -e "mem:0x$jit:x"
            fi
            echo "$name $native $jit" >> "$window.sites"
        done
        /perf record -q -a -g -c 1 -o "$window.data" "$@" -- $b sh /exercise "$phase" > "$window.out" 2> "$window.err"
        /perf script -i "$window.data" > "$window.samples" 2> "$window.decode"
    done
}

echo $$ > /output/pid
measure before
for scope in "$scope"; do
    case "$scope" in
        global) set -- ;;
        pid) set -- --pid $$ ;;
        cgroup) set -- --cgroup /sys/fs/cgroup/inside ;;
    esac
    prefix=/output/$scope
    rc=0
    ebpfos publish /readers --policy safe --library /libcomponent.so --scope "$scope" "$@" > "$prefix.json" 2> "$prefix.err" || rc=$?
    echo "$rc" > "$prefix.rc"
    if [ "$rc" = 0 ]; then
        /info > /output/delayed.bin 2> /output/programs
        measure "$scope"
        if [ "$scope" = cgroup ]; then measure outside; fi
        ebpfos rollback > "$prefix.rollback"
    fi
    ebpfos list > "$prefix.remaining"
done
measure after
$b umount /mnt
