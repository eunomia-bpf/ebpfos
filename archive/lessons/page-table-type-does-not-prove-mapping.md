# Typed PTE bits do not prove a live permitted mapping

A permitted full-width write to a PTE object does not prove that its integer
bits name a live physical page with the right mapping permissions. Likewise,
a fence after changing those bits does not establish that a CPU uses the new
translation. The [native and load-only controls](../../experiments/proto/archive/native-abi/page-table-typed-update/analysis.md)
separate these obligations from ordinary field bounds and write authority.

## What happened

On 2026-10-10, [f8e0bb13](https://github.com/eunomia-bpf/ebpfos/commit/f8e0bb137913c04e0a35114de0f1d7b77889dee0)
published the attempts below. The first failed before KVM; the successful
retry preserved the intended volatile field store and ran two distinct guests.

The [PTE/TLB prototype](../../experiments/proto/archive/native-abi/page-table-typed-update/README.md),
[analysis](../../experiments/proto/archive/native-abi/page-table-typed-update/analysis.md) and
[CSV](../../experiments/proto/archive/native-abi/page-table-typed-update/measurements.csv) cite
`results/px3-page-table-typed-update-20261010-01/` (host volatile-struct
assignment failure) and `results/px3-page-table-typed-update-20261010-02/`
(native mapping guest plus four-vCPU landed-rule load guest). C++'s implicit
struct assignment did not accept a volatile destination; explicit assignment
to the volatile 64-bit PTE field produced the intended store. Raw and CSV retain
both attempts, with 1,024 native updates and seven verifier verdicts.

U's unchanged landed image accepts authorized full-width stores through the
actual leaf-PTE BTF pointer supplied by `ptep_clear_flush`'s fentry context:
preserve bits, clear bits and scalar value 7 (present/RW/user, PFN zero).
These are load-only, never attached/executed. Missing authority and an access
beyond the 8-byte struct reject. Existing INVLPG proof-service use rejects at
fentry, admits with a scalar address in syscall context; no typed invalidation
operation or compiled MM execution follows. Image matches U's published
`094d11884` cohort and its private fixture; verifier budgets remain unchanged.

## Executed preservation follow-up

The October 11 [compiled PTE-store follow-up](../../experiments/proto/archive/native-abi/pte-preserve-jit/analysis.md)
executes 1,024 preserving full-width field stores at the real
`ptep_clear_flush` entry on the unchanged landed-rule image. All fields retain
their bits; all parent/child bytes match the separate native KVM workload.
The program admits at 40 slots / 255 JIT bytes, with 63 processed instructions
and unchanged budgets. Raw `results/proto-pte-preserve-jit-20261011-{01..09}/`
and the adjacent CSVs retain every preparation failure and both final guests.
Only attempt 09 executes the attached body. Native Linux holds the PTE lock,
keeps both pages live and performs the actual copy-on-write replacement and
flush. This closes the previous field-store execution gap for preservation;
it establishes no compiled remapping, PFN lifetime proof or invalidation
protocol. The unproved-PFN-zero control remains unexecuted.

## Root cause

The PTE's field is an integer, not a BTF pointer field to a physical page.
Inference: the approved generic pointer-store checks do not establish its PFN
lifetime, permissible mapping, source ownership, virtual-address association
or shootdown completion. A field write permission is insufficient evidence
for those machine-state effects. Preserve the source's page-table locking,
page references and local/remote invalidation protocol in compiled code.
An entire native page-table update/flush cannot be one KOperation.

The isolated native typed-store and direct-assembly paths both show 512 old-
page reads/stores after a fenced replacement without INVLPG, zero stale
accesses in 512 INVLPG cases. Both pages stay live. This repeats the prior
[fence-versus-invalidation fact](pte-fence-versus-tlb-invalidation.md)
only where that recorded lesson applies; the new observation here is the
landed type rule's lack of mapping proof. Whole-window medians are 572/902
assembly and 594/902 compiled ticks without/with flush; no core-cycle, BPF,
remote completion or reclamation cost is established.

## Options and trade-offs

Inference from the [seven load verdicts and local remapping matrix](../../experiments/proto/archive/native-abi/page-table-typed-update/analysis.md):
checking typed field bounds and per-function authority is necessary but
cannot interpret a scalar PFN as a live page reference. Preserving Linux's
compiled allocation, mapping locks, page references and shootdown protocol
keeps its actual behavior, with substantial compiler/context proof work still
open. Treating PTE permission as sufficient is simpler but leaves the observed
unproved value 7 admitted; that program remains load-only. An arbitrary
mask or inserted guard would change the source behavior and would not supply
the missing ownership and lifetime relation.

Keeping each machine operation visible fits the
[single-instruction boundary](../../docs/design.md#required-properties); wrapping a
native update-and-flush protocol into one operation would hide Linux policy.
The existing scalar-address INVLPG service demonstrates context eligibility
only: its syscall admission supplies neither a typed end-state operation nor
permission to use it from fentry. Changing service registration to bypass
that rejection would leave the entry contract unresolved. The measured
native windows include restoration, invalidations, accesses and calls, so
they do not compare the cost of these future compiled options. Neither the
approved memory rule nor this pilot establishes a complete MM representation.

## Decision and rule location

[Design P1/P3/P4/P7/P8](../../docs/design.md) owns policy-free machine operations and
faithful compiled MM; [approved memory model](../history/idioms/memory-model.md) owns
typed stores. This lesson adds no rule or second verifier extension. Mapping
proof, exact entry eligibility and complete MM execution remain open.

## Notice it early

Pair a permitted field store with a load-only unproved mapping value, missing
authority and out-of-bounds negatives; do not execute the unproved mapping.
Inspect the actual entry context before attributing a refused operation to
its pointer type. For a native remapping control with privately owned live
pages, compare the physical destination before and after invalidation and
restore the original mapping. The [retained matrix](../../experiments/proto/archive/native-abi/page-table-typed-update/measurements.csv)
shows why updated PTE bytes and a successful read are insufficient. Local
success leaves remote completion and reclamation to separate evidence.

## Related lessons

[Fence versus TLB invalidation](pte-fence-versus-tlb-invalidation.md),
[typed memory obligations](typed-memory-model.md),
[execution context](../../docs/dev/lessons/execution-context.md), and
[suspended task state](task-switch-suspended-frame-proof.md).
