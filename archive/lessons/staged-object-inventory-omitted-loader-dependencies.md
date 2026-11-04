# The staged-object inventory omitted twenty TLS libraries

A loader test can pass while some of its dependency objects come from the original source tree. A partial staging inventory does not establish complete engagement of the declared loader slice.

## What happened

The [July 29 Spindle review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-spindle-hpc-staging-plan-review.md), round 2, found the proposed 27-object inventory omitted libtls1.so through libtls20.so explicitly opened by checkTlsSum, which requires sum 210. The plan expanded to 47 distinct regular payloads and required mapping and application selection for each, including dependency, exception and ORIGIN chains. Symlink aliases and startup/non-focal fixtures remained separately scoped. The repaired guest experiment still failed before a completed namei condition, so 47 planned groups are not 47 observed successful guest selections.

The August 2 [formal W6 review](https://github.com/eunomia-bpf/ebpfos/blob/945b68c9/docs/tmp/2026-08-02-w6-spindle-formal01-result-review.md) subsequently validates all 47 focal payloads in each of three KVM boots: 141 per-object selection rows and 204 aggregate selections, with positive engagement for every target. Raw: results/experiments/spindle-staging/20260802T114220Z-w6-formal01/. The repaired slice is observed, but production loader breadth, distributed staging and complete Linux compilation remain outside that result.

## Root cause

The inventory followed prominent test objects rather than the actual executed dependency graph and dynamic dlopen calls.

## Options and trade-offs

Derive the object set from source calls and generated dependencies, then observe each required selection, at analysis/instrumentation effort. A representative subset is legitimate if the claim is explicitly that subset. Counting aliases twice or startup libraries as focal groups inflates coverage. Today’s closure-complete compilation likewise needs real reachable bodies and data, but this manually scoped loader study does not prove a Linux closure or stock admission. No performance gain follows from the inventory repair.

## Decision and rule location

The historical plan required all 47 declared payload groups. [Design Compilation and Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own real dependency closure and bounded counts.

## Notice it early

Compare the planned inventory with every source dlopen, dependency edge and generated object. Force one omitted dependency to use source fallback and verify the engagement oracle notices.
