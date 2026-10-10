# A retained address followed changing mappings; stale translations stayed unobserved

The [TLB transition prototype](../../experiments/proto/nofault-tlb-transitions/README.md)
ran in real four-vCPU KVM on 2026-10-10. At one test-owned `vmap` address it
changed the PTE through page A/read-only, absent, page B/writable and page
A/writable for 16 rounds. Both physical pages stayed allocated. Four CPUs
were probed serially before and after explicit synchronous `INVLPG`; the
original mapping was restored and invalidated before cleanup.

The corrected run delivered 1,152 native load/store pairs and 1,152 compiled
probe reads. After invalidation, every access matched the current mapping:
read-only stores faulted without changing either page; absent reads faulted
with native sentinel / helper zero; writable stores changed only the selected
physical page. Page-fault counts 0/2 and IRQ/preemption/RCU boundaries were
preserved. An actual instruction counter recorded 324 invalidations across
all CPUs, including baselines and cleanup. The instrumented reader admitted
at 149 BPF instructions / 671 JIT bytes.

## Interpretation and limitation

The same address observed A, then a fault, then B, then A again. Readability,
write permission and physical identity are properties of the current
translation, rather than permanent facts supplied by retaining a scalar
address. Redirecting a store or recovering a fault with the wrong source
continuation would change observable behavior. This extends the
[fixed read-only alias control](read-only-alias-nofault-stores.md).

Every access before explicit invalidation also matched the new PTE in both
runs: zero stale native reads, helper reads or stores. Thus this carrier did
not expose TLB retention. The measured equality cannot justify omitting
invalidation or prove that PTE changes are immediately visible. The cause
of the negative control's lack of stale results is unestablished; no cache
retention measurement or tightly adjacent warm/change/access control was
performed. The fixture proves no general shootdown protocol, concurrent
reclamation, physical-page reuse or weaker memory model.

## Trade-offs, evidence and rule location

Test-owned PTE changes keep one virtual address fixed and separate permission,
presence and physical-page effects with small native instruction controls.
Retaining both pages avoids unsafe reclamation during deliberately unflushed
observations, but leaves that lifetime problem open. Explicit invalidation
provides a useful positive control; the unflushed control must expose stale
behavior before it can distinguish competing invalidation implementations.
No product lowering, verifier change or kernel source change was made.

Raw: `results/px3-nofault-tlb-transitions-20261010-01/` and
`results/px3-nofault-tlb-transitions-20261010-02/`. The prototype README
analyzes both and its neighboring [CSV](../../experiments/proto/nofault-tlb-transitions/measurements.csv)
contains counts, final samples, PTE transitions, context and verdicts.
The first run's failure was the separate
[SMP callback context assumption](smp-callback-task-context.md), not a memory
failure. [Design P4/P7/P8](../design.md) owns source effects, context and machine
operations; [AGENTS.md](../../AGENTS.md) owns the bounded execution claims.

Follow-up: the [immediate warm/change/access control](pte-fence-versus-tlb-invalidation.md)
later exposed 2,047 stale native loads and 3,071 stale stores after a PTE write
plus MFENCE, with every immediate-INVLPG case matching the new mapping. It
does not retroactively identify why this earlier carrier showed zero stale
accesses; warming, CPU-local changes and intervening work differ.
