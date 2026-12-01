# A typed store must preserve the verifier's read-side nonnull facts

A pointer field's syntactic BTF type does not describe every fact that stock reads attach to its value. Admitting a store against the weaker description can invalidate nonnull facts already trusted by the verifier, even when the destination and writer authority are correct. [Counterexample and complete matrix](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## What happened

On 2026-10-10 [2fd4a2c8](https://github.com/eunomia-bpf/ebpfos/commit/2fd4a2c8761e07c8cdaea8b0ff3c817d375bde28) published the generic typed-store diagnostic. It rejected scalar 7, incompatible
pointees, wrong-global authority and expired references/RCU pointers, but admitted
NULL into `task_struct.group_leader` (7 processed instructions; never executed).
Stock `BTF_TYPE_SAFE_RCU(struct task_struct)` describes that field as never NULL.
Ordinary BTF pointer syntax did not carry this restriction, so a store check
using only that syntax contradicted the existing read typing. Implementation
stopped and the question returned to the maintainer. [Matrix and CSVs](../archive/experiments/u-imports/typed-pointer-stores-20261010.md);
raw `results/u-typed-pointer-stores-20261010.tar.gz` retains the exact verifier log.

The candidate uses four-vCPU KVM, LLVM 18.1.3, pahole 1.31 and Linux image #34 built from kernel `286c34d8` with the archived diagnostic patch. The program has usable BTF and independently checked global writer authority. Its one-row [counterexample extract](../archive/experiments/u-imports/typed-pointer-stores-nullability-20261010.csv) records actual admission and zero executions. Valid loaded-pointer insertion and the independently checked real LRU writer still reject because persistent destination lifetime/publication is unmodeled. Separately, 64/64 valid `device_is_bound` reads match native/candidate guests; no pointer writer or list topology is executed. [Identities, 33-case matrix and separate read comparison](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

On 2026-10-10 [27bc0e18](https://github.com/eunomia-bpf/ebpfos/commit/27bc0e186dc81e692ddec2a5ae613d04780a5d5a) publishes the renewed read-facts control: 39 KVM verdicts (nine admit, thirty reject) and one untested prerequisite. It shares stock `type_is_trusted` / `type_is_rcu` field predicates even outside the writer's RCU section, because later readers can enter it. Four NULL contradictions now reject at five processed instructions; nullable-list NULL admits at eight, never executed. `cgroups` is absent under `CONFIG_CGROUPS=n`, so it is not a rejection. The real global LRU and valid loaded-pointer insertion still reject at thirteen/five on publication lifetime. The four-vCPU image #1 uses kernel base `286c34d8b`, diagnostic plus concurrent P KOperation edits, LLVM 18.1.3 and pahole 1.31, unchanged budgets. No effect of those P edits is attributed to U. [Analysis and verdict/differential CSVs](../archive/experiments/u-imports/typed-store-read-facts-20261010.md); raw `results/u-typed-store-read-facts-20261010/`.

Its 64/64 valid `device_is_bound` read outputs match separate native/candidate guests. No writer executes, current-task slot dereference remains scalar, and admitted helper typing is not GS lowering. The test patch is removed, preserving P's edits; no product rule or WK gain lands. [Actual renewed scope](../archive/experiments/u-imports/typed-store-read-facts-20261010.md).

The later 2026-10-10 [ad4b9007 control](https://github.com/eunomia-bpf/ebpfos/commit/ad4b9007) corrects the blanket same-allocation restriction: the approved design requires resource proof only where the verifier models lifetime, while ordinary Linux objects follow preserved source discipline. Its 41 KVM verdicts (14 admit, 27 reject) and one untested prerequisite retain required wrong-value/authority/expiry negatives and permit ordinary insertion. Separate guests match 64/64 insertion topology/effect snapshots and 64/64 original read outputs. Candidate Linux #2 is based on `39766d799`, LLVM 18.1.3/pahole 1.31 with unchanged limits. The actual LRU writer instead rejects a union-derived untrusted value at thirteen processed instructions, a distinct [typing gap](union-pointers-and-expired-rcu-share-trust.md). No BPF LRU executes, and the temporary patch is removed. [Later matrix and CSVs](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md); raw `results/u-modeled-store-20261010/` retains initial/final summaries and the separately corrected native-oracle run.

## Root cause

Effective pointee/nullability/address-space and lifetime facts must agree across
reads and writes; field permission plus a syntactic pointer type is insufficient.
The initial diagnostic derived nullability from ordinary pointer syntax/tags while stock `BTF_TYPE_SAFE_RCU(struct task_struct)` supplied the stronger read-side fact. This is the actual incompatible contract, not a demonstrated kernel crash. The later control preserves those read facts while correcting the overstrong ordinary-publication restriction; modeled references and RCU scopes still require their resource checks. General Linux object lifetime is not proven by the finite controls. [Approved boundary and current gap](../history/idioms/memory-model.md).

## Options and trade-offs

Using only ordinary BTF is inexpensive and demonstrably insufficient here. Sharing effective pointee, nullability, address-space and modeled lifetime facts preserves the approved plain Linux representation, but needs consistent read/store checks and modeled transfer where applicable. Forbidding every NULL rejects legitimate nullable fields; making all reads nullable weakens stock analysis. Blanket same-allocation publication is conservative but exceeds the approved boundary and blocks ordinary insertion. The later control follows that boundary at added verifier-checking effort, while the actual union-derived LRU store still rejects. Arena or kptr storage changes remain unselected. No writer performance or WK gain was measured. [Memory-model boundary and alternatives](../history/idioms/memory-model.md), [Design P3/P4/Verification](../../docs/design.md).

## Decision and rule location

The initial failed candidate and overconservative renewed diagnostic are removed. The later corrected diagnostic retains required read-side negatives and executes ordinary insertion, but is also removed with actual union-subobject typing unresolved. Approval remains distinct from a valid implementation. [Memory-model decision](../history/idioms/memory-model.md) owns the current gap, [implementation U](../../docs/implementation.md) holds rollout, and [CONTRIBUTING.md](../../CONTRIBUTING.md) limits authorization. No unsafe program executes, kernel gitlink changes or product rollout follows. [Initial failure](../archive/experiments/u-imports/typed-pointer-stores-20261010.md), [renewed restriction](../archive/experiments/u-imports/typed-store-read-facts-20261010.md), [corrected boundary](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

## Notice it early

List the effective facts stock reads attach to each field and test stores that contradict each one, alongside permitted NULL and valid-publication positives. Require real global BTF validation and distinguish rejected expired pointers from rejection of every publication. A matrix of rejected bad types plus successful reads does not establish safe pointer writes. [Actual cases and exclusions](../history/idioms/memory-model.md).

## Related lessons

[Memory-model gap](typed-memory-model.md), [field permission versus stored value](px2-field-authority-value-type.md), [loaded pointers](loaded-pointer-is-scalar.md), [reference protocols](allocation-reference-protocols.md), [global/static debug linkage](compiler-subprogram-symbols.md), [diagnostic-stream contamination](stderr-contaminated-data-table.md).

The same control's host setup traps have separate records: [PIC libbpf objects](pic-libbpf-shared-llvm-plugin.md) and [the pin's register-state API](verifier-register-layout-is-version-specific.md). They establish neither this store rule nor its later KVM outcome.

The retry's [missing configured-field prerequisite](missing-fixture-prerequisite-not-verdict.md) is an untested case, rather than a fortieth verifier verdict.

The archive validation's distinct [member-root mismatch](retained-archive-layout.md#archive-member-root-versus-filesystem-path) now has its own problem, evidence and trade-offs.

The later 2026-10-10 [nullable-reload destination counterexample](nullable-reload-is-not-a-valid-write-destination.md) is a separate trap: source-derived views first admit real LRU execution, then a nullable reload admits an invalid destination. The unsafe chain never executes and rollout remains stopped; its complete follow-up evidence and options now live in that individual file.

## Per-CPU helper recurrence, 2026-10-11

Nullable ordinary field reads did not protect a separate helper's non-null
promise: a typed-area control stored NULL into `current_task`, called stock
`get_current_task_btf`, then wrote priority. It admitted eight processed
instructions and was never executed. The corrected field obligation rejects
NULL before the helper; valid typed task stores admit, maybe-NULL stores and
unchecked ordinary destinations reject. Final slot controls: three admit,
eight reject; five private-data families match 5,120 separate-native records.
[Before/after messages, initializer diagnostics and raw](../archive/experiments/u-imports/percpu-area-effects-20261011.md)
cite `results/u-percpu-area-effects-20261011/slot-counterexample-sysfs/`,
`slot-final/`, `slot-checked/` and `final/`.

One justified type/field annotation adds a non-null obligation checked at every
typed store/KOperation proof, without promoting ordinary reloads. Static source
initialization must be an actual object of the matching layout; host NULL and
integer initializers withhold the binding. Qualified pointees are refused so
an added tag cannot hide RCU/address-space facts. A blanket non-null list fact
would conflict with actual NULL/poison writer phases and remains forbidden.
[Memory-model.md](../history/idioms/memory-model.md) owns the rule and annotation count;
no new verifier budget, unchecked assumption or general lifetime proof is added.
