# Git-quoted filenames omitted whole historical documents

A Git filename listing can contain quoted escape sequences rather than literal paths. Treating that display form as a filesystem path can silently omit non-ASCII documents from a history review.

## What happened

On 2026-10-10 this pre-October lessons lane initially accounted for 932 literal Markdown paths while the complete era contained 940. Git’s default quoted display hid eight Chinese-named review documents, all committed in [3022791a](https://github.com/eunomia-bpf/ebpfos/commit/3022791a). The final comparison with core.quotepath=false found the eight omissions; the lane read them all in full and incorporated their findings before completion. [Coverage analysis](../history/before-2026-10-reading.md) and its [940-row register](../history/before-2026-10-reading.csv) retain the scope, nine identical archive copies and complete path coverage. This is an observed reading omission, not a compiler or kernel failure.

## Root cause

The path consumer interpreted Git’s human-readable quoted output as literal filenames. Inference: a successful command and a large document count concealed the mismatch until an independent exact-path comparison.

## Options and trade-offs

For this known filename set, disabling quoted display allows exact Unicode paths at small orchestration effort. NUL-delimited output avoids quoting and separator ambiguity for arbitrary filenames, with a parser change. Correctly decoding the display format is also possible but more error-prone. Manually reading only recognizable filenames is cheap and misses the observed documents. A path-coverage comparison catches this real omission without adding product metadata or admission checks. Linux behavior, stock verification and performance were unaffected; the cost was additional full reading and documentation work.

## Decision and rule location

The missing documents were read, and the era collection was extended before closing the lane. [AGENTS.md Rule hygiene and Execution evidence](../../AGENTS.md) owns complete, honest history and bounded claims; the coverage record documents this specific repair. No private verifier, new runtime gate or duplicate rule owner is introduced.

## Notice it early

Include a known non-ASCII filename when checking a history enumerator. Compare literal paths against the completed-read set, retain unresolved paths explicitly and check for leading quotes or escaped octal bytes before declaring coverage complete.
