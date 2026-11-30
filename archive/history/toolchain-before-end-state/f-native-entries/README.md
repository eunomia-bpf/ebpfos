# F: per-function verifier experiment

Run `python3 archive/experiments/f-per-function/run.py --out results/f-<run>`.
The arch port compiles unchanged `fs/eventfd.c`, `fs/pipe.c`, and
`drivers/block/brd.c`. The LLVM pass emits paired BPF objects for each
function materialized by the `-O2` front end. `closure` retains reachable
in-translation-unit definitions; `function` retains only the selected
definition. Each has one synthetic socket-filter entry that calls the selected
global BPF subprogram. Its zero arguments are visible to the stock verifier.
The probe loads programs but does not attach or execute them.

`--scoped-imports --l1` applies Z's typed import pass and loads admitted
sleepable syscall probes against the repository kernel. `--source-inventory`
keeps target source functions that `-O2` normally inlines; it is a separate
inventory and is not used in the original 64-function comparison.

`results/f-current-kernel-20261001/` contains the four-vCPU KVM run on the
repository's Linux 7.1.8+ image. `per-function.tsv` has one row per mode and
function, with first failure, verifier instructions processed when available,
and generated ELF instruction count. `guest.log` is the raw libbpf/verifier
output; `aggregate.json` holds counts. `results/f-final-20261001/` repeats the
objects on upstream Linux 7.1.8. LLVM is Ubuntu clang 18.1.3.

Of 64 materialized functions per mode, four verify in either mode. Five per
mode reach the verifier and fail on argument/pointer types; 55 stop before
verification, chiefly on unresolved kernel imports. Twenty-seven closure
objects are larger, up to 1,621 BPF instructions versus a maximum 433 in
per-function mode, but none of those 27 reach the verifier. This experiment
therefore does not isolate closure size as the reason for rejection. It tests
verifier admission only, not component semantics or takeover. No arena safety
claim follows; arena compat would provide isolation, not verification.

The scoped-import repeat at `results/f-l1-scoped-20261001/` retained 4/64
verified per mode. A generic L1 memory-barrier effect then resolved the
remaining barrier import in two poll functions; the four-case KVM diagnostic
at `results/f-barrier-smoke-20261001/` reached the stock verifier, which
rejected their indirect callback instruction (`unknown opcode 8d`). No poll
verification or component execution is claimed.

The full post-barrier paired run is `results/f-l1-barrier-full-20261001/`:
4/64 verified, 7/64 verifier-rejected, and 53/64 blocked at libbpf open in
each mode. The per-function verifier reasons rank as pointer/argument type
(5), then indirect `callx` (2). The leading pre-verifier imports are
`mutex_lock`/`mutex_unlock` (12 first failures), `.spinlock.text` (7), and
`__folio_put` (4). These require owned-state lock mapping, IRQ-safe wait/wake
transactions, and page handles. The current E2/Z/M1 outputs do not yet
provide a sound pointer-to-handle or pointer-to-arena conversion for every
boundary, so adding BTF tags alone would misdescribe native pointers.

The typed-argument follow-up (`06255bf`) forwards an existing `arg:ctx`
parameter from the BPF context and emits `arg:arena` only when LLVM has
already assigned address space 1. A four-vCPU guest accepted the context
fixture reading `ctx->len` and the arena-tag fixture; raw output is in
`results/f-typed-ctx-field-20261001/`. The arena fixture receives null and
does not demonstrate a usable arena root. Native Linux pointers remain
address space 0, so this rule does not relabel them as arena memory.

The paired rerun with this rule and scoped imports is
`results/f-typed-full-20261001/`: `per-function.tsv` records each of the 128
mode/function results and its first failure plus processed verifier insns;
`guest.log` is the raw four-vCPU KVM output. Each mode remains 4/64 verified,
7/64 verifier-rejected, and 53/64 blocked at libbpf open. Per-function
verifier rejections rank as pointer/argument type (5) and indirect `callx`
(2). The leading first import failures are `mutex_lock`/`mutex_unlock` (12),
`.spinlock.text` (7), and `__folio_put` (4). No closure-size rejection was
observed. The unresolved imports need an ownership and handle cut before
they can use the available L1 lock, wait, page and block effects; M1's block
effects do not yet have the `brd` anchor/page lowering.

`--poll-route` is an experimental typed lowering for indirect `poll_wait`
callbacks. It recognizes a callback loaded from the poll table and a
`wait_queue_head` field passed to it, derives the queue slot by the field's
order in its containing struct, and calls the existing L1 poll effect with
the current handle. The L1 effect uses the scoped file and poll table and
performs the callback and queue registration. It requires a matching owned
queue and wake mapping before live execution. The two affected probes emit
no `callx`; in `results/f-poll-smoke2-20261001/guest.log`, both reach the
stock verifier and then reject on the synthetic null native file pointer
(4 and 5 instructions processed). This is no component execution claim.

The full callback-route paired run is `results/f-poll-matrix-20261001/`.
Each mode remains 4/64 verified, 7/64 verifier-rejected, and 53/64 blocked
at libbpf open. All seven per-function verifier rejections now first report
pointer/argument types; the two former `callx` cases account for two of them.
