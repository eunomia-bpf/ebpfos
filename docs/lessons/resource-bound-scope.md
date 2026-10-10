# Image-wide roles were checked against a different request’s bound

A size limit applies to the object it protects. Image-wide component unions, one loaded closure, published roles and continuation edges are different sets.

## What happened

On 2026-09-22 [commit 837e58b1](https://github.com/eunomia-bpf/ebpfos/commit/837e58b1) found 493 image-wide designations compared with a 64-entry per-epoch edge limit. On 09-24 [commit 8382f61b](https://github.com/eunomia-bpf/ebpfos/commit/8382f61b) found a separate membership check excluding 103 assembly/KOperation symbols actually present in the image. [commit d5d818e0](https://github.com/eunomia-bpf/ebpfos/commit/d5d818e0) then corrected the publication bound from 64 continuation edges to 16 package entries: 17–64 roles had passed an earlier check but could not fit the package. These were preparation failures and corrections, not new stock admissions.

## Root cause

The producer and consumer used different universes and borrowed a neighboring structure’s numeric limit instead of the real request’s capacity.

## Options and trade-offs

Raising a limit or truncating roles avoids one refusal while changing safety or dropping work. Applying each actual structural capacity and actual closure membership costs little and catches the observed mismatch. Removing redundant historical identity gates is consistent with current L1; memory-safe request bounds still matter. This changes neither Linux source behavior nor stock proof budgets and establishes no performance gain.

## Decision and rule location

[AGENTS.md check hygiene/L1 invariant](../../AGENTS.md) and [design compiled runtime](../design.md) own real safety bounds. The old package/edge machinery is retired; its constants are not current architecture rules.

## Notice it early

Name the bounded structure and set explicitly. Test its real maximum and one above it, including non-main-section symbols.
