# Bibliography metadata disagreed with the primary sources

A reachable URL or a compiling citation does not establish correct authors, publication identity or support for the cited claim. Bibliography metadata can remain wrong while every reference resolves in the PDF.

## What happened

The 2026-07-10 [citation record](https://github.com/eunomia-bpf/ebpfos/blob/54e1e038/docs/tmp/2026-07-10-iter-refine-writing-round-10-citations.md) reports 48 initial mechanical errors, including wrong ExtFUSE authors, mismatched Wrapfs/FiST metadata, broad venue strings and an unreachable SWE-Factory repository URL. The repair used the downloaded papers and recorded metadata checks, corrected active entries and retained unused references separately; its final 16 active-entry check passed. The [July 12 citation record](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/cycle-0000-20260712T202757-0700/02-write-gate/iter-refine-writing-20260712T210327-0700/round-10-citation-gate.md) separately normalized the ExtFUSE venue label to USENIX ATC and narrowed service/config wording to what the Kubernetes citation supported. This collection reports those historical checks, without claiming a fresh literature verification.

## Root cause

The initial entries contained incorrect or underspecified metadata and one wrong repository address. Inference: reused labels and related works were treated as interchangeable before checking the actual primary source.

## Options and trade-offs

Checking active claims against their actual papers costs reading effort but preserves precise attribution. A mechanical metadata checker can catch missing fields and canonical-name mismatches cheaply, while a venue synonym alone is not evidence that a paper is false. URL reachability detects access failure but does not validate content. Discarding uncited candidates simplifies the bibliography but loses useful research history; retaining them clearly as unverified or unused avoids overstating their status. These are evidence-quality choices, with no change to Linux semantics, stock admission or performance.

## Decision and rule location

The historical active metadata and claim wording were corrected. [AGENTS.md Safety invariant and Rule hygiene](../../AGENTS.md) owns honest evidence and history placement; [Design Measurement](../design.md) owns present executed claims. No citation annotation or external metadata service becomes a product admission gate.

## Notice it early

Check the title, authors, actual artifact and supporting passage for an active claim. Keep metadata failure, access failure and a claim unsupported by the source as different findings; a successful PDF build does not resolve them.
