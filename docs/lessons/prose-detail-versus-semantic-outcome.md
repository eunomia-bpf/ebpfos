# Different diagnostic wording could reject equal source outcomes

A differential comparator that treats diagnostic prose as the semantic result can reject two arms that satisfy the same object-identity contract. Explanatory labels need not match byte for byte unless the source contract itself is that text.

## What happened

The August 1 [semantic-continuation forward-fix review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-implementation-review.md) found direct and selected S16 using different detail strings. The formal comparison would reject a correct result even though the intended oracle was object identity. The controller made the detail and identity oracle consistent and preserved the ordering open-directory before policy teardown before openat-create. This was a pre-formal review finding, not an executed false semantic mismatch; later raw-identity and return-value limitations were reviewed separately.

## Root cause

The consumer compared an explanatory representation rather than only the actual semantic fields. The review explicitly identifies the differing detail values.

## Options and trade-offs

Compare structured returns, errors and object observations, with modest schema effort, retaining prose for diagnosis. Matching prose can serve a stable expected-transcript oracle when it is truly source output; it is fragile for runner-authored explanations. Dropping identity comparison would hide wrong-object behavior. These choices retain Linux observable semantics and change no stock-verifier rule; comparator repair supplies no performance gain.

## Decision and rule location

[AGENTS.md Execution evidence and Rule hygiene](../../AGENTS.md) owns factual bounded review; [design Measurement](../design.md) owns independent semantic outcomes. The historical detail mismatch was repaired. [Exact numeric outcomes](success-class-erased-numeric-syscall-results.md) records the separate obligation not to normalize source return values away.

## Notice it early

Change only a diagnostic label and verify the semantic verdict stays the same. Record observed identity separately from expected identity and explanatory prose.
