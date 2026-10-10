# Copies of copied pipe buffers outlive first-generation cleanup

The [native KVM prototype](../../experiments/proto/tee-descendant-retirement/README.md)
used real `tee` calls from an original queue to a child, then from that child
to a grandchild. Rebinding the original and child, draining their full
contents and closing every predecessor descriptor still left the grandchild
carrying old methods in all 24 cases. After native `synchronize_rcu` and a
3 ms hold, reads entered 40 old confirm and 24 old release wrappers. Old
release entry occurred 3.10538–4.89013 ms after grace completion. No old call
was running when that grace period began.

The grandchild had one page reference after its two predecessors closed.
Both predecessor drain orders gave the same outcome. Explicitly rebinding
all three buffers, or creating the grandchild after its parent was rebound,
selected new methods in all 48 controls. All 216 pipe histories matched and
returned 295,488 bytes. The resident tables delegate to unchanged native
methods; anonymous confirm wrappers return zero for the absent native hook.

This extends [the first-duplicate observation](px1-tee-operations-rebind.md):
complete cleanup of a known original and first-generation effect does not
account for another copy that effect produced. Effect ownership and method
rebinding must follow copies of copies. A descendant inherits the target
present at creation, and later predecessor rebinding or removal does not
change the stored target in that descendant. A grace period cannot discover
and remove those future calls by itself.

[Analysis and adjacent CSV](../../experiments/proto/tee-descendant-retirement/analysis.md)
cover `results/px1-tee-descendant-retirement-20261010a/`, with 72 cases,
888 control calls and retained compressed raw. This sequential fixture did
not edit tables concurrently with pipe operations, and all code remained
resident. It demonstrates neither a race-closing publication protocol nor
safe unloading or compiled eBPF replacement. The safety obligations remain
in [the design](../design.md).
