# Implementation TODO

The one current TODO for the end state in [`design.md`](design.md). Work that
existed only to mix native Linux and eBPF at run time is removed (see
"Not part of the design" there); its record is in
[`history/2026-10-06-implementation-before-end-state.md`](history/2026-10-06-implementation-before-end-state.md).
Raw evidence goes under `results/<run>/` (untracked).

## Goal

The minimal kernel that runs BusyBox, compiled automatically from unmodified
Linux source into verified eBPF components, boots and runs BusyBox with no
native kernel code except KOperations; then larger configurations.

## Headline

Two levels, both from the whole-image batch (lane WK,
`experiments/wk-whole-kernel/STATUS.md`): functions admitted on their own
out of the image's IR functions (the gradient), and closure-complete
functions (every member of the call closure admitted, no external native
dependency); then whether the kernel boots and runs BusyBox as eBPF.

## Current phase: whole-image batch, failures fixed by cluster

Course correction 2026-10-07: a week of closure-by-closure pilots, censuses
and documents (287 of 587 commits were docs) moved closure-complete only from
59 to 98 of 21,462, and nothing compiled and verified the whole image. From
now on:

1. **WK runs the whole image**: every function compiled to a BPF global
   function and verified on its own by the stock verifier against its
   callees' BTF prototypes, limits unchanged; per-function results; failures
   clustered by cause; rerun after every compiler change.
2. **Owners fix the largest cluster in their area** with a generic compiler
   rule. A rule is accepted by the increase in admitted functions in the next
   full run plus one representative differential test (KVM, native Linux run
   separately). No hand-picked small closures, no per-closure fixtures.
3. **Core first**: the core common closure (locking, scheduling, printk,
   allocation, tracepoints; `experiments/m2-busybox-set/CORE.md`) before
   subsystems; the pipe milestone follows the core.
4. **Deferred until the core is admitted**: extending the switching formal
   model beyond its obligation list, per-process kernel views (P10), new
   related-work and catalog documents, new censuses.
5. **Detour check at every review**: is WK running and did the admitted
   count rise; is each lane fixing its largest cluster with a generic rule;
   is the core first; was scope added.
6. **Lane rules** (the reasons are in [`lessons.md`](lessons.md)): WK is the
   only full run, and a quick check covers only the functions a rule touches;
   compute a rule's expected gain from WK's rows before trying it; fix your
   regressions before adding rules; one owner per idiom, design and code; a
   design-level question gets a half-page end-state rule and one stock KVM
   control before code.

Reports are short: a table of rule, functions newly admitted, differential
test. Disk is shared (125 GB): never copy the canonical IR/BTF/images; keep
raw outputs compressed.

## Lanes

| Lane | Model | Work | Oracle |
|---|---|---|---|
| WK | assistant (assistant model) | Whole-image batch: compile and verify every IR function on its own, cluster failures, derive closure-complete | `experiments/wk-whole-kernel/STATUS.md` (one page) and compressed per-function table |
| U | assistant (assistant model) | Effect idioms as compiler rules (field and global writes, locking, allocation and ownership, reference counts, unknown loop bounds), largest WK cluster first, core first; owner of per-CPU (design and code) and of the memory-model control (BTF-typed pointers, typed pointer-chain reads, field write authority checked by L1) | Admitted-count increase in the next full run; one differential test per rule |
| V | assistant (assistant model) | Type idioms as compiler rules (lists and container-of, RCU, user-memory transfers, tagged pointers, unions/bitfields, offset bounds, barriers), largest WK cluster first, core first | Same |
| P | assistant (assistant model) | Assembly-file functions through the LLVM MC lifter, core and most-reached first | Same; one differential test per instruction family |
| SC | assistant (assistant model) | Static calls and indirect calls: close target sets so closures stop reaching unavailable bodies and unresolved calls | Barrier table and closure-complete from the next full run |
| M2 | assistant (assistant model) | Switching frozen as an obligation list; core common closure (`CORE.md`); documentation cleanup: one-page STATUS pages, round narratives and superseded experiments moved to `docs/history/` | `CORE.md`; every STATUS page one page; links and tools still working |
| LS | assistant (assistant model) | Historical review delivered: 120 lessons with trade-offs and evidence in [the index](lessons.md), through commit `144d5fc8`; subsequent lane findings extend the relevant lesson or add a file | [Review scope and document checks](history/2026-10-10-lessons-review.md); all 34 starting entries preserved |
| PX1 | assistant (assistant model) | Prototypes: components, switching and the runtime (live replacement, layout migration, effect ledger, waits, rollback, per-process views) | `experiments/proto/<name>/README.md` per prototype; lessons when they teach one |
| PX2 | assistant (assistant model) | Prototypes: verification and code generation (largest core functions, code quality, dispatch cost, typed-pointer model gap, loops, stack) | Same |
| PX3 | assistant (assistant model) | Prototypes: machine operations, entry and bootstrap (KOperations, system-call entry, interrupt context, boot, faulting loads, memory ordering) | Same |
| RW1–RW3, OM1, OM2 | — | Stopped; their documents stay as written | — |
| Q, I, R, S, M3, LK | — | Stopped | — |
| contributor duty | contributor (cluster `ebpfos-supervisor`, local-large with local-small subagents only, no assistant) | Differential tests of compiled closures against native Linux run separately | Mismatches reported as defects with the failing input |
