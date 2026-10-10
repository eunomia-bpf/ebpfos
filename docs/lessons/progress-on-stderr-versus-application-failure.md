# The direct loader wrote valid progress to stderr

An empty-stderr success rule can reject a correct application when its normal progress stream uses stderr. Removing an audit wrapper can also move the same messages from a source log to the direct process stream.

## What happened

The August 2 [Spindle preflight 5](https://github.com/eunomia-bpf/ebpfos/blob/85f6932b/docs/tmp/2026-08-02-w6-spindle-preflight-attempt-5.md) records the direct loader exiting zero but failing diagnostic_ok because file_is_empty rejected 44 ordered dlstart progress lines. Pinned test_driver uses test_printf, and without the Spindle audit client libtestoutput routes those records to stderr. Source Spindle still correctly had empty launcher stderr because its audit client captured progress in first-party logs. [Preflight 6](https://github.com/eunomia-bpf/ebpfos/blob/4673c1fa/docs/tmp/2026-08-02-w6-spindle-preflight-attempt-6.md) passed the exact source-derived 44-line transcript after repair; the [formal review](https://github.com/eunomia-bpf/ebpfos/blob/945b68c9/docs/tmp/2026-08-02-w6-spindle-formal01-result-review.md) records three completed boots. Raw: results/experiments/spindle-staging-preflight/20260802T113300Z-spindle05/ and results/experiments/spindle-staging/20260802T114220Z-w6-formal01/.

## Root cause

The oracle reused the wrapped source-launcher stderr expectation for an unwrapped direct loader with a different output route. The report identifies the source functions producing the valid messages.

## Options and trade-offs

Check the exact expected progress and separately require correct exit status, with small source-oracle effort. Ignoring stderr entirely hides actual errors; demanding emptiness discards valid source behavior. Substring matching can accept missing or reordered work. These choices change no stock verifier semantics and preserve the actual application contract; correct transcript evidence supplies no loader speed or distributed staging result.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual outcomes and bounded claims. The historical runner kept distinct source, direct and withdrawn transcript contracts.

## Notice it early

Trace each output stream through wrappers and libraries. Run a positive source case before defining an empty-log predicate; retain missing, extra, reordered and error lines as failures.
