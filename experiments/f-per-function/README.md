# F: per-function verifier experiment

Run `python3 experiments/f-per-function/run.py --out results/f-<run>`.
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
