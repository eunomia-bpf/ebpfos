# Typed PTE bits do not prove a live permitted mapping

The [PTE/TLB prototype](../../experiments/proto/page-table-typed-update/README.md),
[analysis](../../experiments/proto/page-table-typed-update/analysis.md) and
[CSV](../../experiments/proto/page-table-typed-update/measurements.csv) cite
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

[Design P1/P3/P4/P7/P8](../design.md) owns policy-free machine operations and
faithful compiled MM; [approved memory model](../idioms/memory-model.md) owns
typed stores. This lesson adds no rule or second verifier extension. Mapping
proof, exact entry eligibility and complete MM execution remain open.
