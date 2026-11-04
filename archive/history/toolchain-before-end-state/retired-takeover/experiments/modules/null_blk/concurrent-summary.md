# Concurrent no-storage request takeover, 2026-10-02

The null_blk oracle now runs two threads through the same held `O_DIRECT`
device descriptor. Each thread performs sixteen aligned 4 KiB writes and
reads at disjoint offsets, yielding 64 operations per phase. It runs in the
native, absent-provider fallback, source-component, return-to-native and
detached phases, alongside the existing 1 MiB `dd` workload.

In real KVM on clean kernel `7.1.8-00226-gda9178954994`, all five phases
passed. The source-derived `null_process_cmd` provider passed the stock
verifier. The component phase completed 75 routed requests with **zero new
native route entries**; missing-provider fallback recorded one fault, and
native entry count resumed after switching back. The guest returned
`M3_NULL_ORACLE_RC=0`. The kernel image and null_blk/configfs modules had
matching release strings.

Raw module build and guest output: `results/m3-nullblk-concurrent-20261002/`.
The supplied package is the previously admitted source-derived no-storage
fixture, not a generic `blk_mq_ops.queue_rq` package. This establishes request
completion under this concurrent workload; it does not establish data
persistence, memory-backed modes, polling, or timer completions. No arena is
used. Incremental cost: zero effects, zero arch headers, zero driver code;
only the oracle and runner changed.
