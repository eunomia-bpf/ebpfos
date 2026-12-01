# Recursive type comparison revisited the same graph pairs

Comparing full recursive type graphs can take exponential work if every path starts another traversal of already compared pairs. A compiler can stall while checking metadata even when the underlying type graphs are finite.

## What happened

The 2026-10-05 [aa84791d native-graph record](https://github.com/eunomia-bpf/ebpfos/blob/aa84791d/experiments/v-verifier/BTF-GRAPH-RECOVERY.md) identifies exponential traversal in an abandoned repeat attempt. The final graph comparisons shared visited node pairs. The record preserves the abandoned attempt rather than claiming it completed. Raw: `results/v-btf-pointees-20261005.tar.gz`.

The final replay imported 33 prototypes, repeated successfully with zero additional recoveries, and reproduced each loaded object section, including BTF. Its 100 compiled objects still had zero stock admissions in complete four-vCPU KVM loads. This establishes repeat stability for those inputs, not a quantified worst-case complexity bound, a runtime-performance gain or new Linux execution.

## Root cause

The record directly identifies repeated graph traversal and its shared-pair repair. Inference: branching recursive references multiplied equivalent comparison work when the visited state was local rather than shared across the comparison.

## Options and trade-offs

A depth cutoff bounds work cheaply but can refuse faithful deep types or accept incomplete equality if treated incorrectly. Name/size-only equality loses real qualifier, member and callback distinctions. Sharing already visited pairs preserves the full structural comparison with extra small compiler bookkeeping; incompatible members and unsupported annotations must still fail. A visited pair terminates recursion, not a proof that unexamined fields agree. This fits [Design recursive type versions](../../docs/design.md) and leaves stock validation unchanged. The evidence measures no new compile-time or runtime speed ratio.

## Decision and rule location

The historical comparison shared visited pairs and checked the final pass for repeat stability. [Design types/layouts and Compilation](../../docs/design.md) own faithful recursive graphs; [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits promoting a bounded check to proof. The observed traversal failure was repaired; no general complexity proof is claimed.

## Notice it early

Use branching mutually recursive records and callbacks, with a mismatch beyond a shared subtree. Measure actual traversal work and repeat-pass behavior, retaining abandoned or timed-out attempts as incomplete.

## Accessed-layout recurrence, 2026-10-11

The [object-argument step](../archive/experiments/u-imports/typed-object-arguments-20261011.md)
first followed unused callback/data targets from `device` into a different
`file` layout. A nominal-only alternative would miss the layout of a loaded
pointee. The final checker shares visited pairs for embedded layouts, then
walks source SSA uses and checks each loaded object's direct layout before its
offsets can become ordinary BTF accesses. Unknown/dynamic addresses remain on
the existing lowering; pointer members carry nominal targets, not embedded
layouts. A changed nested leaf width rejects in the host control. The earlier
positive test had checked a legacy tag instead of the new argument attribute;
its corrected assertion checks both and changes native BTF to include the
complete leaf. These controls establish checked cases, not graph completeness
or new WK admissions. Raw: `results/u-typed-object-arguments-20261011/`;
[host extract](../archive/experiments/u-imports/typed-object-arguments-20261011-host.csv).

## Duplicate callback contracts, 2026-10-11

The [SC native-contract check/CSV](../archive/experiments/sc-static-calls/NATIVE-CALL-CONTRACTS-20261011.md)
finds equal complete native `fwnode_handle` graphs at IDs 41803/41804.
Rejecting distinct IDs produced three false callback-prototype refusals in
four selected firmware bodies. The existing graph checker now also compares
callable record contracts, sharing visited pairs inside the complete graph;
return and argument paths retain separate active walks. A repeated pointer
pair is not a recursion failure, and an actual recursive backedge does not
excuse a changed later member or annotation. Anonymous roots remain distinct;
new controls retain these cases.
Scoped product lowering replaces five indirect calls; two property calls keep
the argument-limit refusal. Other whole-image writer/key effects remain open,
so no WK admission or execution gain follows from this host check. Raw:
`results/sc-native-call-contracts-20261011.tar.gz`.
