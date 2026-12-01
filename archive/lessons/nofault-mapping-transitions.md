# A retained address followed changing mappings; stale translations stayed unobserved

A retained virtual address can change readability, write permission and physical identity as its page-table mapping changes. An invalidation control that never exposes stale translations cannot distinguish a correct shootdown from omission of invalidation, even when all positive access checks pass.

## What happened

On 2026-10-10 [3a10af08](https://github.com/eunomia-bpf/ebpfos/commit/3a10af08) published both runs of
the [TLB transition prototype](../experiments/proto/archive/native-abi/nofault-tlb-transitions/README.md).
It ran in real four-vCPU KVM. At one test-owned `vmap` address it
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

The existing image is Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63/GCC 13.3/GNU ld 2.42; Clang 18.1.3/BPF v3 compiles the instrumented reader and libbpf C API controller. Both native and compiled instruction logs are retained. Neither a BPF store nor an invalidation KOperation is implemented by this control.

## Root cause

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

## Options and trade-offs

Test-owned PTE changes keep one virtual address fixed and separate permission,
presence and physical-page effects with small native instruction controls.
Retaining both pages avoids unsafe reclamation during deliberately unflushed
observations, but leaves that lifetime problem open. Explicit invalidation
provides a useful positive control; the unflushed control must expose stale
behavior before it can distinguish competing invalidation implementations.
No product lowering, verifier change or kernel source change was made.

Retaining the source address and its real fault continuation preserves the measured Linux effects; treating its former mapping as permanent or redirecting stores loses them. Keeping both pages allocated avoids reclamation hazards at small fixture memory cost while leaving reuse/reclamation untested. Tightly adjacent warming, PTE change and access could improve sensitivity but needs another measured control; guessing why no stale result occurred is unsupported. Static source memory authority and unchanged verifier rules still apply under [Design P3/P4/P7/P8](../../docs/design.md). No access or shootdown timing was measured, so the result gives no performance trade-off measurement.

## Decision and rule location

Raw: `results/px3-nofault-tlb-transitions-20261010-01/` and
`results/px3-nofault-tlb-transitions-20261010-02/`. The prototype README
analyzes both and its neighboring [CSV](../experiments/proto/archive/native-abi/nofault-tlb-transitions/measurements.csv)
contains counts, final samples, PTE transitions, context and verdicts.
The first run's failure was the separate
[SMP callback context assumption](smp-callback-task-context.md), not a memory
failure. [Design P4/P7/P8](../../docs/design.md) owns source effects, context and machine
operations; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the bounded execution claims.

## Notice it early

Record the actual address, PTE, selected physical page, store destination and fault status across each transition. Count executed invalidation instructions rather than deriving them from dispatch. Require a deliberately unflushed control to expose stale behavior before using it to compare invalidation implementations; keep failed fixture assumptions and successful memory checks separate.

## Related lessons

[Remote callback contexts](smp-callback-task-context.md), [fixed read-only aliases](read-only-alias-nofault-stores.md), [shared bytes behind read-only mappings](read-only-alias-not-immutable.md), [status and destination effects](nofault-copy-error-destination.md), [x86 publication control sensitivity](x86-message-publication-controls.md).

Follow-up: the [immediate warm/change/access control](pte-fence-versus-tlb-invalidation.md)
later exposed 2,047 stale native loads and 3,071 stale stores after a PTE write
plus MFENCE, with every immediate-INVLPG case matching the new mapping. It
does not retroactively identify why this earlier carrier showed zero stale
accesses; warming, CPU-local changes and intervening work differ.
