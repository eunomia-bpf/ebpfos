# Normal component check, apache, 2026-12-01

Question: did the checked memory-accounting protocol observation in
22111eca6b admit both programs? Producer3210, normal guest check3213.
Queue and execution receipts both returned0. Setup: frozen Native
c6426300d8, 4vCPUs, 2048MiB, existing exporter --verify-only,
without trusted retry, using the same component producer.

| Program | Result | Instruction | Category | Log truncated |
|---|---|---:|---|---|
| inet_accept | refused | 240 | offset_bounds | false |
| tcp_close | accepted | none | verified | false |

The failed map-value pointer arithmetic uses tm.tm_wday * 3 to address
cfg->weekdays after time64_to_tm. The callee writes the stack struct tm;
the normal verifier does not infer that returned weekday's 0..6 range.
The source now validates unsigned weekday/month indexes before map access
and keeps the 29-byte date write inside the observed response length.

The common length observations cover all three protocols; the date handling
is compiled only for HTTP. No request or reply is truncated. Invalid
configuration delegates before consumption; an invalid returned calendar
index frees the unqueued reply and delegates before consumption.
Kernel, verifier, image and Native base remain unchanged.

Captured checker text is stored verbatim in per-program .log.gz files.
The Apache diagnostic is untruncated.
metadata.json retains verdict fields and generated instruction context.
generated.log.gz retains the object's disassembly, source locations and
relocations, including the map lookup and skb_put call sites.
The existing producer host --dry-run returned0 for all3protocols before
queue submission; no new unit-test source or compiler mechanism is added.
Limits: 1accepted, 1refused program; no fully verified component, no cohort,
no new throughput, p99, reply comparisons or runtime tier-count result.
Next: producer and normal guest check of the source adjustment.
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/wmem-apache-verdicts/verifications.json.
