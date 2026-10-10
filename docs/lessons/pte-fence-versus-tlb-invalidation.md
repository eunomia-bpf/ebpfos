# A memory fence left a warmed translation active after the PTE changed

On 2026-10-10 the [immediate-access prototype](../../experiments/proto/tlb-immediate-access/README.md)
ran 6,144 native load/store pairs in real four-vCPU KVM. A single assembly
block warmed read/write translation to page A, wrote its test-owned PTE to
A/read-only, absent or B/writable, executed `MFENCE`, optionally executed
`INVLPG`, then loaded/stored through the original address. It restored and
invalidated the original mapping before returning. Saved disassembly shows
no calls or unrelated loads between warming, PTE change and access.

Without immediate invalidation, all 1,024 read-only-target stores still wrote
A. Of 1,024 absent-target loads/stores, 1,023 still read/wrote A and one faulted.
All 1,024 B-target loads/stores still used A. Thus the new PTE disagreed with
2,047 loads and 3,071 stores. With `INVLPG`, every one of 3,072 observations
matched the new permission, presence and physical page. All warm-value,
classified destination and IRQ/preemption/RCU/page-fault count checks passed.
Counts 0/2 were tested; actual context was 4,608 hard interrupt observations
and 1,536 IRQ-disabled task observations.

## Cause and interpretation

Memory ordering and translation invalidation have distinct effects. The
barrier ordered the PTE store, but the hardware could still use a cached
translation containing the old permission and physical page. A successful
store through the absent or read-only PTE was a write to the still-allocated
old page, rather than exception recovery. A B-target store wrote A until
invalidation. Native exceptions only handled accesses that actually faulted.
The one fresh absent observation's cause was not established; retention is
an allowed observed outcome, not a universal requirement.

The [earlier mapping-transition control](nofault-mapping-transitions.md)
showed zero stale accesses. This tighter control demonstrates retention on
the same image. It also changes warming, CPU-local PTE updates and intervening
work, so it does not identify which difference caused the earlier negative
result. A clean unflushed run cannot substitute for a distinguishing test.

## Trade-offs, evidence and current rule location

Keeping both pages allocated makes the stale physical destination observable
without a reclamation race. Restoring/invalidation within every block makes
the next trial start from a known translation. This isolates native fence
and invalidation semantics at the cost of excluding compiled KOperations,
concurrent shootdown completion, freed-page reuse, NMI, timing and other
architectures. No kernel source, verifier semantics or product lowering was
changed. A product lowering must preserve both the source memory-order
operation and its distinct translation operation; substituting one loses
the measured permission and destination effects.

Raw: `results/px3-tlb-immediate-access-20261010-01/`. The prototype README
analyzes the run and its neighboring [CSV](../../experiments/proto/tlb-immediate-access/measurements.csv)
records all 48 aggregate cases, final samples, PTE/CR metadata and verdict.
Per-call counters cover every repetition. [Design P4/P8](../design.md) owns
source memory effects and machine operations; [AGENTS.md](../../AGENTS.md)
owns the bounded execution scope. Notice this with a distinct old/new physical
pattern and both permission and absent targets: read-only reads alone cannot
expose stale write permission, while destination snapshots distinguish old
and new physical writes.
