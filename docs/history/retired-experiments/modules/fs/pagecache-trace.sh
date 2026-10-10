#!/bin/sh
# SPDX-License-Identifier: MIT
# Trace generic page-cache operations during a mounted filesystem oracle.
set -eu
trace=/sys/kernel/tracing

case "${1:-}" in
start)
    busybox mount -t tracefs tracefs "$trace"
    echo 0 > "$trace/tracing_on"
    for symbol in generic_file_read_iter generic_file_write_iter \
                  filemap_read generic_perform_write filemap_add_folio \
                  filemap_get_read_batch __filemap_get_folio_mpol \
                  filemap_dirty_folio copy_folio_from_iter_atomic __folio_put; do
        fields=
        case "$symbol" in
        filemap_add_folio) fields='mapping=$arg1 folio=$arg2 index=$arg3' ;;
        filemap_get_read_batch) fields='mapping=$arg1 index=$arg2 last=$arg3' ;;
        __filemap_get_folio_mpol) fields='mapping=$arg1 index=$arg2' ;;
        esac
        echo "p:m3_$symbol $symbol $fields" >> "$trace/kprobe_events"
    done
    echo 1 > "$trace/events/kprobes/enable"
    : > "$trace/trace"
    echo 1 > "$trace/tracing_on"
    printf 'M3_PAGECACHE_TRACE_BEGIN\n'
    ;;
stop)
    echo 0 > "$trace/tracing_on"
    busybox cat "$trace/trace"
    printf 'M3_PAGECACHE_TRACE_END\n'
    ;;
*)
    exit 2
    ;;
esac
