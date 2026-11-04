# The FUSE baseline imposed an extra write-denial policy

A read-only test command does not make read-only and writable views feature-equivalent. Giving only one baseline an extra permission denial changes the mechanism contract being compared.

## What happened

The July 29 [Bazel RQ2 official-source follow-up](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-build-action-rq2-plan-review.md) found sandboxfs mappings marked read-only while namei retained lower-file write semantics. The plan switched sandboxfs to writable:true so both relied on the same lower modes and ownership; the generated action remained read-only. The repair preceded the planned comparison, so no performance delta from it was measured.

## Root cause

The plan equated the workload’s current read behavior with the filesystem’s allowed operations and gave one arm additional policy.

## Options and trade-offs

Match the lower permission contract in both arms, with small configuration effort. A deliberately read-only sandbox comparison is valid if both arms implement that same denial. Reporting only common reads can bound observations but cannot support full feature-equivalence claims. Removing Linux permission checks or changing source writes to fit a baseline loses fidelity. Stock safety admission remains unchanged; any cost of extra policy needs its own matched measurement. Today’s compiled Linux retains real permissions and uses native Linux separately as oracle.

## Decision and rule location

The historical mapping contract was corrected before execution. [Design P4 and Measurement](../../docs/design.md) and [AGENTS.md Safety invariant](../../AGENTS.md) own source fidelity and matching baselines.

## Notice it early

Compare allowed operations, modes, ownership and mount policy as well as the command being timed. Include a permission-sensitive write control when claiming equal filesystem contracts.
