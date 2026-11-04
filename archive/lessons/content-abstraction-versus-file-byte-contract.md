# A reduced-content view changed the file contract

Serving a shortened or transformed file to reduce application input is a new file-content contract. It cannot simultaneously stand as ordinary Linux file behavior for consumers that require the original bytes, offsets or identity.

## What happened

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), candidate K3, rejected substituting source-code skeletons at the VFS read boundary as a transparent context-cost optimization. It identified byte-dependent consumers such as builds and hashes, and interactions with seek, mappings, line numbers and diagnostics. It also noted that the pathname hook did not receive the application’s token-budget or consumption intent. This is a historical design rejection, not a recorded compiler failure or an executed content-transformation benchmark. The review refers to an earlier doc08 analysis not retained in this package; this collection does not adopt its external token-saving figures.

## Root cause

Inference: a useful application-level abstraction was proposed at an OS interface whose callers expected the exact underlying file contract. The hook lacked information to distinguish consumers that consented to an abstraction from those requiring bytes.

## Options and trade-offs

Expose reduced content through an explicit application/tool interface, at integration effort, while retaining the original file for exact consumers. An explicitly distinct file/view can also define new content semantics if callers opt in. Transparently changing ordinary read results is cheap to describe but creates obligations for offsets, mappings and every caller. Today compiling unmodified Linux requires preserving its actual bytes and effects under P4; stock memory-safety acceptance cannot authorize replacing them with a summary. No measured end-to-end or verifier benefit was established by this rejected proposal.

## Decision and rule location

The candidate was rejected in the historical review and was not an implemented product feature. [Design P4 and differential testing](../../docs/design.md) owns Linux equality; [AGENTS.md Product architecture](../../AGENTS.md) owns compiling unmodified source. Application summarization is a separate opt-in contract, not a compiler shortcut.

## Notice it early

Use the same file through read, seek, mapping, hashing and an exact build consumer. Identify which caller agreed to transformed content; if no such agreement exists, retain the original byte contract.
