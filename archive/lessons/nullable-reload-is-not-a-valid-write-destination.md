# A nullable reload did not establish a valid write destination

Checking a pointer store's value type and writer authority does not prove that a subsequently loaded pointer is a valid destination. A candidate allowed NULL in a nullable field, reloaded it as an ordinary typed pointer, and admitted a write through that result. The [source-view control](../archive/experiments/u-imports/typed-store-source-views-20261010.md) exposes a destination-validity gap distinct from storing NULL into a field that stock reads already promise is nonnull.

## What happened

On 2026-10-10, [0df18484](https://github.com/eunomia-bpf/ebpfos/commit/0df18484e46816182fc1fb31745118fdaca4a78a) published 42 follow-up KVM admission verdicts: ten admit, 32 reject, plus one missing prerequisite without a verdict. Source-derived zero-offset `list_head *` arguments passed stock global-call checking; wrong task/scalar inputs rejected. Fixed-array field branches then let the independently checked real `__bpf_lru_node_move_to_free` admit at 68 processed instructions. Its 64 topology/effect snapshots matched unchanged native IR in a separate guest. These were C++ diagnostic preparation helpers, not integrated compiler rules. [Verdicts](../archive/experiments/u-imports/typed-store-source-views-20261010.csv), [64 differential pairs](../archive/experiments/u-imports/typed-store-lru-differential-20261010.csv).

The final load-only global wrote NULL to nullable `list_head.prev`, reloaded it as `R3=ptr_list_head()`, and wrote to `R3->prev`. The verifier admitted ten instructions under the unchanged million-instruction limit. Its stored value had the correct type and the writer had field authority. This invalid-destination program was **never executed**; controller exit 3 stopped rollout, and the temporary kernel patch was reversed. Required wrong-value, missing/other-global authority, expired RCU/reference and invalid-global-argument negatives still rejected. [Exact trace and scope](../archive/experiments/u-imports/typed-store-source-views-20261010.md).

Candidate Linux #2 used base `39766d799e0f`, LLVM 18.1.3, pahole 1.31 and four-vCPU KVM; the analysis records candidate/native image hashes. [b3f1c604](https://github.com/eunomia-bpf/ebpfos/commit/b3f1c6040dff0f90db58d360c7babcd516a14a6b) retained the combined initial/follow-up raw as `results/u-modeled-store-20261010.tar.gz` after byte verification and pushed analysis/CSVs. The [retirement extract](../archive/experiments/u-imports/typed-store-source-views-retirement-20261010.csv) records 115 files archived. This lessons review ran no verifier or writer.

## Root cause

An ordinary BTF-walked pointer supplied protected-read typing without retaining a maybe-NULL destination fact. Allowing stores through that type exposed an additional safety obligation. Exact stored-value type, field permissions and modeled lifetime checks did not establish this address's validity. This is the [recorded verifier counterexample](../archive/experiments/u-imports/typed-store-source-views-20261010.md), not an observed crash or proof that every original Linux writer is invalid.

## Options and trade-offs

The alternatives below describe the decision before the strict retry. The
selected rule and its current limitations are recorded under “Corrective
control” and “Decision”; approval does not make that implementation complete.
[Dated decision and strict retry](../history/idioms/memory-model.md).

- **Retain/check nullable destination facts generically:** could reject this chain while preserving legitimate nullable publication, source addresses and layouts. It needs coordinated read/write analysis and new controls; effort and admission/performance effects remain unmeasured. It is a proposed extension of the checking model, not a landed fix. [Current question](../history/idioms/memory-model.md).
- **Rely explicitly on preserved Linux source validity for ordinary destinations:** could keep faithful source code without proving every destination from arbitrary bytecode. It narrows the memory-safety claim and requires an maintainer decision; the existing ordinary-lifetime assumption does not authorize this additional assumption. [Decision boundary](../archive/experiments/u-imports/typed-store-source-views-20261010.md).
- **Forbid every nullable store or waive destination checks:** the former loses valid nullable Linux fields; the latter cannot support the observed safety property. Blanket representation changes add compiler/runtime effort and alter layouts. Neither fits the current [design verification model](../../docs/design.md#verification) or [CONTRIBUTING.md](../../CONTRIBUTING.md) authorization.

The [SSA-origin correction committed on 2026-10-10](https://github.com/eunomia-bpf/ebpfos/commit/3bca42d8ca8b0dddc4356b26731320fde238c4e8)
refines candidates without granting a new read fact. Inference from its
[controls and canonical subset](../archive/experiments/u-imports/pointer-origins-20261010.md):
checking only the outer instruction is cheaper, but loses an integer origin
hidden by a select, PHI, GEP or freeze. Following all incoming SSA origins
costs analysis effort and conservatively excludes cyclic flows and unproved
load/call producers. That can withhold useful candidates until those
producers have checked contracts; non-null metadata alone cannot provide one.
Scalar output is byte-identical and destination authority spans are equal
before and after. No source guard, layout, instruction, stock budget or
runtime performance changes are established by this host-only correction.
Construction/publication and live versus poisoned object states remain
separate obligations in the [memory model](../history/idioms/memory-model.md).

## Corrective control, 2026-10-10

The [strict retry](../archive/experiments/u-imports/typed-store-nullable-destination-20261010.md)
on L1 base `070ca0e24` preserves `PTR_MAYBE_NULL` on unestablished component
field reads. The former NULL-reload destination now rejects at eight
instructions; an explicit source check admits at thirteen. Required wrong-value,
authority and expired-reference negatives still reject. Source-checked insertion
matches 64/64 topology/effect snapshots in separate KVM guests. Canonical LRU
now rejects at its unchecked nullable destination, so the previous admission
cannot be carried forward. Rbtree integer parent addresses and hlist storage
remain separate reported gaps. The temporary private fixture is diagnostic;
whole-image facts and construction/publication tracking are still required.

The [all-writer compiler control](../archive/experiments/u-imports/pointer-field-facts-20261010.md)
adds a second NULL writer, initializers, unknown aliases and partial/bulk/assembly
writes to the candidate facts. `isKnownNonZero` alone cannot establish a BTF
pointee: Linux's poison constants are nonzero integer addresses. The host
negative keeps those as unproved values and permits no read-side promotion.
Candidates must also account for external initialization; missing definitions
cannot establish a non-null field. These diagnostics do not implement L1's
construction/publication proof.

The same canonical image has a resolved NULL store in `list_sort` to
`list_head.next`, reported with 278 resolved writes and one initializer for
that slot. A global non-null list annotation would conflict with actual
Linux behavior before considering opaque assembly. Keep the field nullable
until a checked phase obligation distinguishes temporary construction or
exclusive mutation from published reads. This is source analysis, not a
new guest execution or permission to drop the store.

The [SSA-origin follow-up](../archive/experiments/u-imports/pointer-origins-20261010.md)
finds that excluding only a direct `inttoptr` is insufficient: a select between
a non-null argument and a poison constant was counted as two non-null
candidates and made the field a candidate. Effective nullability stayed true;
this was a host accounting error, not a verifier admission. The generic
correction follows pointer SSA origins and excludes unproved load/call results
even with non-null metadata. Twenty host controls preserve source bytes and
distinguish real pointer joins from integer-address joins. Nine canonical core
bodies retain six integer-address stores and `list_sort`'s NULL write; no fact
is promoted. LLVM 18 has no `IntToPtrOperator` class: the first build's error is
retained, and `Maintainer::getOpcode()` handles instructions and constant
expressions. This changes no verifier budget or source instructions.

## Decision and rule location

The [2026-10-10 all-writer step](https://github.com/eunomia-bpf/ebpfos/commit/6aca6a49fb47a4ea57a55897810b634956dd124a)
visits 20,965 functions and 65,590 write sites, resolving 2,824 pointer-field
slots and recording 103,187 conservative unknown-writer/initializer events.
That last number is neither distinct functions nor verifier failures.
Every candidate retains `effective_nullable=1`; nine safety controls and 25
scalar controls pass without changing source IR. A global conservative unknown
count is simple and avoids unsafe promotion but can block unrelated fields;
more precise alias/effect accounting costs analysis effort and still requires
checked writers, construction, publication and exclusive mutation. Inference:
phase-sensitive facts could recover valid Linux writes without inserting NULL
checks, but this step demonstrates no such admission or performance result.
[Analysis, key CSV and measured host cost](../archive/experiments/u-imports/pointer-field-facts-20261010.md)
record 15.86 seconds and 1,372,140 KiB peak RSS. These are host analysis costs,
not a second compilation batch or a verifier rollout.

The operator selected strict destination facts and directed work to continue
without waiting. No product kernel gitlink, compiler rollout or WK gain is
claimed by the diagnostic. [Memory-model.md](../history/idioms/memory-model.md) owns the
current rule; the earlier admitted real LRU does not establish arbitrary
object lifetime or current strict admission.

## Notice it early

Test pointer publication followed by reload **and use as a destination**, alongside invalid stored values and authority negatives. Keep an unsafe negative load-only and retain the exact global validation/register trace. This proposed matrix extension follows the [ten-instruction admission](../archive/experiments/u-imports/typed-store-source-views-20261010.csv); successful read or valid-object differentials alone miss it.

Include a second writer, implicit zero initialization, poison values and an
exclusive mutation that temporarily stores NULL. Inspect the candidate and
effective facts separately; an unresolved writer must remain visible.
[All-writer controls](../../tools/componentizer/idioms/test_pointer_field_facts.py)
and the original `list_sort` NULL store make these observed requirements.

Exercise the actual unoptimized SSA forms as well as compiled C: optimization
can turn a PHI into a select or erase the freeze/GEP that the analysis needs
to follow. The [twenty-control matrix](../archive/experiments/u-imports/pointer-origins-controls-20261010.csv)
checks those forms without executing their functions. Compare candidate,
effective-nullability and integer-address counts separately; the original
wrong candidate did not become an admitted pointer permission.

## Related lessons

[Read-side nonnull field promises](typed-store-read-facts.md), [union and expired RCU trust](union-pointers-and-expired-rcu-share-trust.md), [memory-model gap](typed-memory-model.md), and [field permission versus value type](px2-field-authority-value-type.md).
