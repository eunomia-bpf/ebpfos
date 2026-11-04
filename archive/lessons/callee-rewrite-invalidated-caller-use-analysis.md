# Rewriting a callee hid the caller's original callback uses

A pass classified callback arguments from their complete source-use graph,
but rewrote a storing callee before classifying its callers. The new scalar
packet operations then replaced the source uses the classifier expected.
Equivalent modules could receive different ABI treatment solely because of
function order.

## What happened

On 2026-10-10, [commit `ca69f1be`](https://github.com/eunomia-bpf/ebpfos/commit/ca69f1be7992ea6d990fa3f3d9066658235ac784)
published the known-relay extension. The first leaf-first host control failed:
converting the storing leaf introduced packet uses before the relay's
code-only argument was analyzed. The repair computes all eligible argument
facts from the original module before rewriting any callable.
[Analysis and CSV](../../experiments/v-verifier/CODE-FORWARDING-20261010.md)
retain the failed control under `results/v-code-forwarding-20261010.tar.gz`,
`host/`, and the final `host-complete/summary.json`.

The final host suite covers six positive code-use shapes, ten exclusions,
reversed module order, extracted declarations and changed-body rechecks.
The representative relay control matches 4,096 separate native/eBPF KVM
pairs across six words; six globals verify at 118 processed instructions.
LLVM 18.1.3/BPF v3 and the report's canonical native/stock test-run #108
images are recorded in its CSV. `irq_domain_set_info` now emits in its
scoped comparison, but unresolved handler dependencies prevent a Linux
admission claim. WK's next containing delta remains pending.

## Root cause

Analysis and mutation read different representations within one traversal.
After the leaf ABI changed, the caller no longer presented the original
forwarding graph. This was lost compiler evidence, not proof that the
Linux callback had gained memory uses or invocation authority. The
[actual patch](https://github.com/eunomia-bpf/ebpfos/commit/ca69f1be7992ea6d990fa3f3d9066658235ac784)
introduces `checkedCodeValues` before the rewrite loop; available bodies
still need their complete source graph checked on each pass invocation.

## Options and trade-offs

Interleaving analysis and rewriting is simple but makes coverage depend on
module order. Analyzing the original graph first adds a small compiler phase
and preserves the source meaning while using the existing stock-compatible
scalar transport. Teaching analysis both old and new ABI representations
could support iterative rewriting, but adds state and risks treating generated
packet accesses as source authority. Retaining a separate immutable source
graph costs memory and correspondence work. No compiler-time or runtime
comparison isolates these alternatives. All must preserve original stores,
equality and operand effects, and must leave unknown calls unresolved under
[design P2–P4/P9](../../docs/design.md).

## Decision and rule location

The [function-pointer idiom](../history/idioms/function-pointer-calls.md) owns
analysis before rewriting; the [C++ argument pass](../../tools/componentizer/idioms/address_value_arguments.h)
implements that order. This transports existing code bits and logical types;
it proves no target set, data-pointer access or destination-write permission.
[Implementation](../../docs/implementation.md) still requires WK admission credit.

## Notice it early

Place the same leaf and relay definitions in opposite module orders, then
compare converted arguments and retained source effects. Recheck a definition
that gains an unsupported use after preparation. The
[host control](../../tools/componentizer/idioms/test_code_value_arguments.py)
does both; it remains distinct from executed differential comparisons.

## Related lessons

- [Observed callback values and the physical ABI](observed-code-value-argument-abi.md).
- [Rebuilt PHIs erased saved instruction identities](llvm-rewrite-erased-saved-users.md).
- [Caller and callee contracts are distinct](caller-callee-contracts-are-distinct.md).
- [Prepared candidate rules changed the baseline](candidate-preparation-changed-baseline.md).

The U non-NULL forwarding rule repeats this trap through BTF annotations: the first full test run changes its result when definitions are reversed because a newly emitted memory contract is mistaken for an explicit source precondition. The compiler now marks emitted memory contracts and excludes them from source-precondition inference, preserving the distinction through repeated passes and extraction. Existing reversed-order and idempotence controls, the required-memory controls, full make test and paired KVM pass ([lane CSV](../../experiments/u-verifier/runs.csv), raw `results/u-x4-explicit-contracts/`). No source instruction or pointer authority is added. The fixed read-only argument rule extends that distinction to the whole-image non-NULL producer itself: source inference ignores generated call preconditions while ABI consumers still recognize them. A regression emits the actual BTF contract, adds a NULL outer caller and reruns the original caller analysis; both forwarded facts must disappear. Raw `results/u-x4-readonly-arguments/` retains the focused compiler and KVM diagnostics.

The scalar byte-profile follow-up exposes phase order within one invocation: the first pass emitted a bounded writable interface, while rerunning it added read permission alone from the same whole-image caller facts. Settle read-only contracts immediately after the byte profiles, before the remaining argument inference. Wider scalar and erased-pointer inputs then keep their extents and contract across both kinds of rerun. The baseline failure, full compiler checks and paired KVM inputs remain under results/u-x4-reader-profiles/; [configuration and lane CSV](../../experiments/u-verifier/x4-reader-profiles/config.json). A mandatory source byte profile can also impose its checked read-only region requirement without becoming a source non-NULL fact; optional and explicit probe profiles retain their roles. Forwarding through a scalar or void pointer must carry the callee's required byte span plus its constant offset, rather than reverting to the pointer's source pointee size. The source-only and caller-before-leaf controls preserve executable IR and contract stability, and paired KVM retains the old rejections, new executions and invalid-input refusals ([mandatory profiles](../../experiments/u-verifier/x4-mandatory-profiles/config.json), [forwarding](../../experiments/u-verifier/x4-forwarded-profiles/config.json)). These remain checked caller obligations, not a proof of native caller capacity or whole-image admission gain. A later reader-description pass must also retain a sole existing non-NULL precondition while adding the scalar byte extent: skipping every annotated argument leaves void pointers unsized, while relabeling an original source tag as generated loses its origin. The tagged conditional-reader control preserves that precondition on paths that skip the read, and combined forwarding/repeated-emission controls retain the byte span and original tag ([configuration](../../experiments/u-verifier/x4-nonnull-reader-profiles/config.json)). The same byte-size analysis must preserve ordinary read-only qualifiers, alone or with non-NULL, and use an already checked fixed read-only extent during forwarding. Complete read-only descriptions remain unchanged; unknown object roles and genuinely unbounded void views still refuse. A formerly unsized bounded void view becomes a positive control, while a variable-offset view retains the unsupported-size refusal ([qualified-reader configuration](../../experiments/u-verifier/x4-qualified-readers/config.json)). The read-only checker must also retain finite source index ranges when deriving and checking that region: original masks, guards, bounded loops and same-argument joins can all select more than one offset. Preserve the caller prefix separately from a forwarded callee's local root. An indexed profile must close the read-only use graph before writer description: a partial read inside a guarded writer must not displace its existing write contract. Unqualified readers may already load through fault-handled probe access; that is not a baseline bounded-region refusal. The paired bounded-memory controls keep their read-only role explicit, distinguish those old admissions, and require short, NULL and unsized inputs to reject ([bounded-reader configuration](../../experiments/u-verifier/x4-bounded-readers/config.json)).
