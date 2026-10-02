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
                  filemap_dirty_folio copy_folio_from_iter_atomic __folio_put; do
        echo "p:m3_$symbol $symbol" >> "$trace/kprobe_events"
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
