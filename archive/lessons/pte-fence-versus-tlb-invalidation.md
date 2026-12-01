# A memory fence left a warmed translation active after the PTE changed

A page-table store and a memory fence do not make cached permissions and physical destinations disappear. A compiler that substitutes memory ordering for translation invalidation can preserve the PTE bytes while changing which page a source access reads or writes.

## What happened

On 2026-10-10 [023772d6](https://github.com/eunomia-bpf/ebpfos/commit/023772d6), the [immediate-access prototype](../experiments/proto/archive/native-abi/tlb-immediate-access/README.md)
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

The cited README identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3/GNU ld 2.42, PREEMPT_DYNAMIC/PREEMPT_RCU, with CR0.WP enabled and a Clang 18.1.3 controller. Raw: `results/px3-tlb-immediate-access-20261010-01/`; the [CSV](../experiments/proto/archive/native-abi/tlb-immediate-access/measurements.csv) has 48 aggregate cases, four mapping records and a final verdict. Final samples are distinct from counters covering all repetitions. No BPF KOperation was compiled, admitted or executed.

## Root cause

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

## Options and trade-offs

Treating a fence as sufficient is cheap and contradicted by the measured permission/destination effects. Preserving the source fence and its separate invalidation operation keeps Linux's hardware semantics and costs each operation the source actually requires. Adding invalidations to every access could conceal stale-translation bugs but changes observable behavior and adds unmeasured latency. Native instruction controls isolate the mechanism with less compiler effort, while faithful compiled KOperations still need their own proof and differential execution under [Design P1/P3/P4/P8](../../docs/design.md). No verifier extension or budget change is implicated.

Keeping both pages allocated makes the stale physical destination observable
without a reclamation race. Restoring/invalidation within every block makes
the next trial start from a known translation. This isolates native fence
and invalidation semantics at the cost of excluding compiled KOperations,
concurrent shootdown completion, freed-page reuse, NMI, timing and other
architectures. No kernel source, verifier semantics or product lowering was
changed. A product lowering must preserve both the source memory-order
operation and its distinct translation operation; substituting one loses
the measured permission and destination effects.

## Decision and rule location

[Design P4/P8 and KOperations](../../docs/design.md) owns distinct source memory-order and translation effects; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence limits. This native result neither supplies a new product lowering nor proves concurrent shootdown completion or lifetime safety.

## Notice it early

Notice this with a distinct old/new physical
pattern and both permission and absent targets: read-only reads alone cannot
expose stale write permission, while destination snapshots distinguish old
and new physical writes.

## Related lessons

[Mapping-transition negative control](nofault-mapping-transitions.md), [remote callback context](smp-callback-task-context.md), [fault-dependent stores](fault-status-store-effects.md), [typed memory model](typed-memory-model.md).
