# Selected-target traversal skipped completed symlink cleanup

A new early-return path in pathname lookup must release the traversal state held by the normal path. Installing a selected target without completed-symlink stack cleanup breaks that lifetime protocol.

## What happened

The July 29 [final-file implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-namei-ext-final-file-selection-implementation.md) records review finding generic selected-target traversal omitted symlink-stack cleanup. Kernel 621aff8d1bb52fad718f11fd882c956d6a5686ae repaired the completed-link release and retained borrowed/owned target cleanup. The modified-kernel functional run results/phase1/20260729T220000Z-f1e5e1e1/ passed 117 cases including selection through a followed logical symlink. This is a source-review lifetime defect and subsequent bounded test, not an observed leak or sanitizer crash in the old path.

## Root cause

The new selected-target branch bypassed cleanup associated with earlier traversal, although that state still existed independently of the selected object.

## Options and trade-offs

Rejoin normal completion or explicitly perform the required cleanup at the new branch, with modest kernel-integration effort. Rejecting all symlink-reached selection limits the supported workload and must be declared. Ignoring cleanup or bypassing final permission/LSM completion loses Linux semantics. Today’s compiled control flow must preserve these lifetimes and be stock-admitted; a manually repaired native hook is historical evidence only. No performance change was isolated.

## Decision and rule location

The historical selected path released completed symlink state and added a focused functional case. [Design P4, Execution and Verification](../design.md) owns source effects/lifetimes; [AGENTS.md Product architecture](../../AGENTS.md) prevents restoring a policy-specific native path.

## Notice it early

At every early return, enumerate held path references, link-stack entries and deferred cleanup from preceding source operations. Exercise the branch after following a logical symlink.
