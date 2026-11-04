# A language package changed the English PDF section labels

A document package can alter generated headings even when all authored prose is English. Source checks and a successful LaTeX build can miss the resulting language mismatch.

## What happened

The July 30 [mechanism-story revision](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-paper-mechanism-story-revision.md) records removing the unnecessary ctex package after the English PDF rendered Chinese section labels. The writing step passed paper checks, snapshot generation and visual inspection; a second independent review confirmed rendering. This is a historical publication-build repair, with no kernel execution or compiler result attached.

## Root cause

The language package changed automatic labels used by the document. The report identifies the package and visible symptom, without claiming a deeper LaTeX engine fault.

## Options and trade-offs

Remove an unused language package or explicitly configure the intended labels, with small document effort. Keeping the package may be appropriate for an actually multilingual document but needs deliberate output settings. Text-only checks are cheap; visual inspection of generated labels verifies the rendered artifact. Linux fidelity, stock admission and product performance are unaffected by this publication-tool repair.

## Decision and rule location

The historical English build removed ctex. [AGENTS.md Rule hygiene](../../AGENTS.md) keeps retrospective failures in lessons and current product work in [implementation.md](../../docs/implementation.md); this creates no product gate.

## Notice it early

Inspect the generated title, headings, captions and bibliography labels after package changes. A clean compilation log is not a rendering oracle.
