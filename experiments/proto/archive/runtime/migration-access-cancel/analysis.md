# Cancellation owns pending access, not an active continuation

The [preceding handoff](../migration-access-handoff/README.md) retained a
reservation after the parent returned. This follow-up measures who may release
that reservation when a cancellation entry competes with continuation startup.
Earlier [generation checks](../migration-cancel-check-window/README.md) and
[migration store ownership](../migration-store-ownership/README.md) concerned
undo of a running migrator. Here cancellation consumes a normal continuation's
transferred access; no migration undo, journal or generation is used.

## Setup and ordered operations

The 24-byte shared record contains counter/marker words and a version word.
Its low two bits are original=0, closed=1 and ready=2. A reservation adds 4;
closure sets bit 0 while retaining the count. Copying requires exactly 1,
swaps the two words and publishes 2. This explicitly changes their field meaning
without changing their BTF record. The 32-byte continuation holds selected
offset, increment, phase and completion; a separate 32-byte diagnostic hold
record and two 96-byte private actor reports retain execution observations.
[Maps](maps.csv) and [BTF layouts](layouts.csv) cover all 64 loaded copies.
No pointer is stored in the continuation. Its only produced offset is 0.

CPU 1 reserves 0→4, increments the original counter, records the next increment
and pending=1, then actually returns. Only afterward does CPU 2 start a separate
continuation invocation. A control claims pending=1→running=2 atomically before
selecting its counter address. The negative policy only reads pending=1.
The diagnostic hold follows field selection. CPU 1 closes 4→5, attempts
cancellation by CAS pending=1→cancelled=3, tries an independent writer and
copy, then releases and joins CPU 2. Cancellation releases the reservation only
if its pending claim succeeds. A successful continuation marks done=4 and
releases; a continuation that observes cancelled after its write skips release,
avoiding a second subtraction. That late observation cannot undo its field access.

| Policy | Cancellation at the boundary | Copy before continuation return | Outcome per guest |
|---|---|---|---|
| No cancellation/migration | None | None | 16 complete both increments |
| Started but marked pending | Wins 1→3, releases 5→1 | 16 copies succeed | Resumed increments change marker |
| Claim running before access | CAS sees 2, rejects 16 | 16 copies reject at word 5 | Both increments preserved |
| Cancel before start | Wins 1→3, releases 5→1 | 16 copies succeed | Later continuation rejects 125, no write |

Every one of the 48 independent late writers rejects with 16. In the running
control, continuation release 5→1 permits the later copy. Fresh reads and a
fresh increment then use the current layout. In the negative case, the field
address selected before cancellation still names offset 0, now the marker.
Copying and admission have succeeded; memory accesses stay in bounds, yet the
wrong logical field changes. With initial counter 100, marker 1,000, parent +1,
continuation +3, following +5 and read bias 14, the running control returns
101/104 and ends at counter 109, marker 1,000, read 123. The negative policy
returns 101/1,003 and ends at counter 106, marker 1,003, read 120. Cancelling
before start returns continuation error 125 and ends at counter 106, marker
1,000, read 120. Omitting the second increment is correct for successful
pre-start cancellation; its identical counter alone would miss the negative
policy's extra marker write.

## Execution and evidence

Raw: `results/proto-migration-access-cancel-20261011-01/`, the only attempt.
Clang 18.1.3 compiles the same C body at O2 for native x86 and BPF `-mcpu=v3`.
The C++ controller links the canonical static libbpf archive in place. The
runner reuses committed [KVM transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), archives
that source and reads the existing kernel image in place. Image SHA256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and
1,024 MiB RAM. The image contains project services; fixtures use ordinary
TC/map/atomic/bpf_loop verifier/JIT paths. No pristine-image or product-boot
claim is made. Neither boot records WARNING, BUG, Oops or unstable-clock notices.

Each separate guest completes 64 trials, 768 snapshots, 128 actor reports,
576 source entries, 128 reservations/releases, 64 parent returns, 48 held
continuations, 48 continuation writes and 16 expected continuation rejections.
Thirty-two cancellations win; sixteen reject while running. Sixteen early
copies reject; all 48 migrations eventually succeed. Timeouts, recursion
misses and unexpected errors are zero. [Cases](cases.csv), [stages](stages.csv),
[reports](reports.csv) and [summary](summary.csv) retain the complete histories.
The extractor independently reconstructs every ordered operation, state and
actor report and checks exact native/JIT equality. TC return zero and syscall
success remain separate from recorded source returns/errors. `parent_done`
and `caller_done` record actual returns; skipped phases have `executed=0`.
[Attempts](attempts.csv) includes both actual KVM boots; builds and first
extraction succeed. The exact executed sources and first extraction log remain.

All 64 [admissions](admission.csv) load 339 BPF instructions / 1,781 JIT bytes /
two functions. Verification processes 3,176 instructions with 173 total and
231 peak states at the unchanged 1,000,000 work limit. Complete level-two logs
are 1,477,362 bytes each, below the inherited 16 MiB buffer. Queried translated
and JIT lengths match saved bytes; all map/BTF fields and function lengths are
checked. Sources, LLVM IR, objects, disassemblies, actual JIT bytes, full logs,
identities and guest output remain compressed. No canonical input is copied.

## What this establishes

The running claim protects the demonstrated start/cancel boundary and preserves
pending cancellation. It changes ownership before field access, rather than
checking cancellation after the write. The diagnostic reservation is not a
proposed per-call charge for the product's quiescent-state design. Stock
`bpf_loop` implements a finite diagnostic hold; no production loop is capped
and no timing or liveness bound is inferred. Only one continuation and one
cancel/migration attempt are measured. Real workqueue APIs, arbitrary aliases,
replay, cancellation retry, record reuse, owner death, overflow, source lock/RCU
discipline, generated continuations, whole-call drain and code retirement
remain open. This result is a protocol failure/control, not a compiler repair
or a proof of general replacement safety.
