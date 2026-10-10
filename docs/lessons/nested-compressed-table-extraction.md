# Compressed tables inside archives missed the complete table reader

An archive member's compression suffix does not change whether its contents are a result table. Routing compressed CSV/TSV through a text-preview path instead of complete table parsing can omit row counts and outcome distributions while the raw table remains available.

## What happened

On 2026-10-10 [76e85540](https://github.com/eunomia-bpf/ebpfos/commit/76e85540) removed the compressed-member exclusion from CSV/TSV parsing. The result reader now wraps nested gzip streams and passes their full decoded lines to the same table parser used for uncompressed members. The [frozen reader diff](https://github.com/eunomia-bpf/ebpfos/commit/76e85540) and [contemporaneous record](https://github.com/eunomia-bpf/ebpfos/blob/76e85540/docs/lessons/headerless-result-tables.md) retain that correction. This was retained-data orchestration, with no new KVM run or admission verdict. It also recognized historical binding schemas and increased a separate JSON reading bound to 128 MB; those changes do not mean every large or malformed member was recovered.

## Root cause

The reader had identified the inner table suffix but required `not compressed` to take its complete-table branch. The later text fallback did not provide the same table semantics. The diff establishes the routing defect; it supplies no measured count of every previously affected archive. Compression, table schema and outcome meaning are separate classification decisions.

## Options and trade-offs

Keeping preview extraction bounds some work but can lose available table observations. Expanding every member to disk increases shared storage pressure and is unnecessary. Streaming nested gzip into the complete parser costs decompression/parser work while preserving row accounting without copying canonical inputs. Compact aggregates still need explicit schema and outcome roles; complete reading does not make an inventory an admission result. Large JSON remains separately bounded and unsupported/malformed data stays explicit. Linux fidelity, unchanged stock acceptance and runtime cost are unaffected; faithful compact evidence fits [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md).

## Decision and rule location

[results-records.py](../../scripts/results-records.py) owns archive-member routing and table extraction; [result-record-batches.py](../../scripts/result-record-batches.py) coordinates rereads. [AGENTS.md](../../AGENTS.md) owns analysis/CSV publication before raw deletion. Retained raw permits a reread; already removed raw cannot be asserted available.

## Notice it early

Compare compressed and uncompressed representations of a table using the same schema and expected row/outcome counts. Inspect complete-parser versus fallback selection, including gzip members nested in tar. Report actual unreadable/limited members instead of interpreting an empty preview as zero outcomes.

## Related lessons

[Header recognition](headerless-result-tables.md), [outcome columns](result-outcome-column-selection.md), [streamed archive adapters](streaming-tar-text-wrapper.md), [bounded previews](bounded-log-previews.md), [disk pressure](disk-pressure.md).
