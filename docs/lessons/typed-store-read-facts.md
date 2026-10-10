# A typed store must preserve the verifier's read-side nonnull facts

A pointer field's syntactic BTF type does not describe every fact that stock reads attach to its value. Admitting a store against the weaker description can invalidate nonnull facts already trusted by the verifier, even when the destination and writer authority are correct. [Counterexample and complete matrix](../../experiments/u-imports/typed-pointer-stores-20261010.md).

## What happened

On 2026-10-10 [2fd4a2c8](https://github.com/eunomia-bpf/ebpfos/commit/2fd4a2c8761e07c8cdaea8b0ff3c817d375bde28) published the generic typed-store diagnostic. It rejected scalar 7, incompatible
pointees, wrong-global authority and expired references/RCU pointers, but admitted
NULL into `task_struct.group_leader` (7 processed instructions; never executed).
Stock `BTF_TYPE_SAFE_RCU(struct task_struct)` describes that field as never NULL.
Ordinary BTF pointer syntax did not carry this restriction, so a store check
using only that syntax contradicted the existing read typing. Implementation
stopped and the question returned to the operator. [Matrix and CSVs](../../experiments/u-imports/typed-pointer-stores-20261010.md);
raw `results/u-typed-pointer-stores-20261010.tar.gz` retains the exact verifier log.

The candidate uses four-vCPU KVM, LLVM 18.1.3, pahole 1.31 and Linux image #34 built from kernel `286c34d8` with the archived diagnostic patch. The program has usable BTF and independently checked global writer authority. Its one-row [counterexample extract](../../experiments/u-imports/typed-pointer-stores-nullability-20261010.csv) records actual admission and zero executions. Valid loaded-pointer insertion and the independently checked real LRU writer still reject because persistent destination lifetime/publication is unmodeled. Separately, 64/64 valid `device_is_bound` reads match native/candidate guests; no pointer writer or list topology is executed. [Identities, 33-case matrix and separate read comparison](../../experiments/u-imports/typed-pointer-stores-20261010.md).

On 2026-10-10 [27bc0e18](https://github.com/eunomia-bpf/ebpfos/commit/27bc0e186dc81e692ddec2a5ae613d04780a5d5a) publishes the renewed read-facts control: 39 KVM verdicts (nine admit, thirty reject) and one untested prerequisite. It shares stock `type_is_trusted` / `type_is_rcu` field predicates even outside the writer's RCU section, because later readers can enter it. Four NULL contradictions now reject at five processed instructions; nullable-list NULL admits at eight, never executed. `cgroups` is absent under `CONFIG_CGROUPS=n`, so it is not a rejection. The real global LRU and valid loaded-pointer insertion still reject at thirteen/five on publication lifetime. The four-vCPU image #1 uses kernel base `286c34d8b`, diagnostic plus concurrent P KOperation edits, LLVM 18.1.3 and pahole 1.31, unchanged budgets. No effect of those P edits is attributed to U. [Analysis and verdict/differential CSVs](../../experiments/u-imports/typed-store-read-facts-20261010.md); raw `results/u-typed-store-read-facts-20261010/`.

Its 64/64 valid `device_is_bound` read outputs match separate native/candidate guests. No writer executes, current-task slot dereference remains scalar, and admitted helper typing is not GS lowering. The test patch is removed, preserving P's edits; no product rule or WK gain lands. [Actual renewed scope](../../experiments/u-imports/typed-store-read-facts-20261010.md).

## Root cause

Effective pointee/nullability/address-space and lifetime facts must agree across
reads and writes; field permission plus a syntactic pointer type is insufficient.
The diagnostic derives nullability from ordinary pointer syntax/tags while stock `BTF_TYPE_SAFE_RCU(struct task_struct)` supplies the stronger read-side fact. This is the actual incompatible contract, not a demonstrated kernel crash. Also, a pointer live at the store instruction does not establish that it remains live in another object's field. [Decision and rejected publication cases](../idioms/memory-model.md).

## Options and trade-offs

Using only ordinary BTF is inexpensive and demonstrably insufficient here. Sharing effective pointee, nullability, address-space and modeled lifetime facts between reads and stores could preserve plain Linux addresses/layouts, but needs a generic consistent contract and persistent ownership-transfer relation; neither is established by the failed patch. Forbidding every NULL would reject legitimate nullable fields. Making all reads nullable would weaken the stock analysis and introduce checks/source behavior obligations; the experiment authorizes no such change. Rejecting all cross-object publication is conservative but blocks the valid insertion and real LRU writer. Arena or kptr representations carry different storage/ownership semantics and remain unselected alternatives. These options cost compiler/verifier work; no writer performance or WK gain was measured. [Memory-model decision and prior options](../idioms/memory-model.md), [Design P3/P4/Verification](../design.md).

## Decision and rule location

The initial candidate is removed and retained only as a failed test patch; its question returned to the operator. The renewed diagnostic rejects the bounded NULL contradictions but is also removed with persistent publication unresolved. Approval of the generic rule remains distinct from a valid implementation. [Memory-model decision](../idioms/memory-model.md) owns the hold, [implementation U](../implementation.md) holds rollout, and [AGENTS.md](../../AGENTS.md) limits verifier authorization. No unsafe program was executed, submodule change landed or compiler rule rolled out. [Initial decision](../../experiments/u-imports/typed-pointer-stores-20261010.md), [renewed outcome](../../experiments/u-imports/typed-store-read-facts-20261010.md).

## Notice it early

List the effective facts stock reads attach to each field and test stores that contradict each one, alongside permitted NULL and valid-publication positives. Require real global BTF validation and distinguish rejected expired pointers from rejection of every publication. A matrix of rejected bad types plus successful reads does not establish safe pointer writes. [Actual cases and exclusions](../idioms/memory-model.md).

## Related lessons

[Memory-model gap](typed-memory-model.md), [field permission versus stored value](px2-field-authority-value-type.md), [loaded pointers](loaded-pointer-is-scalar.md), [reference protocols](allocation-reference-protocols.md), [global/static debug linkage](compiler-subprogram-symbols.md), [diagnostic-stream contamination](stderr-contaminated-data-table.md).

The same control's host setup traps have separate records: [PIC libbpf objects](pic-libbpf-shared-llvm-plugin.md) and [the pin's register-state API](pinned-verifier-register-offset-api.md). They establish neither this store rule nor its later KVM outcome.

The retry's [missing configured-field prerequisite](missing-fixture-prerequisite-not-verdict.md) is an untested case, rather than a fortieth verifier verdict.

Archive retirement also caught a member-root mismatch: the validation used
`results/<run>/...` although tar members began at `<run>/...`. The failed lookup
kept raw intact; relative lookup then verified every byte before deletion.
[Retirement extract](../../experiments/u-imports/typed-pointer-stores-retirement-20261010.csv).

## Approved lifetime boundary and later control

The earlier retry's same-allocation restriction on every publication exceeded
[the approved design](../design.md#verification). Only lifetimes actually modeled
by the verifier require its resource proof; ordinary Linux objects follow the
preserved source discipline. The later control corrects that restriction and
matches 64/64 ordinary insertion topology snapshots, while still rejecting
expired references/RCU and acquired-reference escape. It does not prove general
object lifetime. The actual LRU writer rejects a union-derived untrusted value,
a distinct [stock typing gap](union-pointers-and-expired-rcu-share-trust.md).
[Later matrix and scope](../../experiments/u-imports/typed-store-modeled-lifetime-20261010.md).
