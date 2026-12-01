# Normal component check, memcached, 2026-12-01

Question: did the checked memory-accounting protocol observation in
22111eca6b admit both programs? Producer3211, normal guest check3214.
Queue and execution receipts both returned0. Setup: frozen Native
c6426300d8, 4vCPUs, 2048MiB, existing exporter --verify-only,
without trusted retry, using the same component producer.

| Program | Result | Instruction | Category | Log truncated |
|---|---|---:|---|---|
| inet_accept | refused | 214 | memory_bounds | true |
| tcp_close | accepted | none | verified | false |

The failed byte load reads cfg->response in the lowered memcpy loop.
The configuration pointer comes from BPF_FUNC_map_lookup_elem, while the
copy destination comes from skb_put. The source length loaded from the
map has no array-size bound, so the recorded loop reaches offset8780,
the end of the8780-byte map value. This is a source map read, not a new
nullable skb pointer. The source now captures the request and response
lengths once, bounds each against its existing array and reuses those
observations for matching, allocation, copying and accounting.

The common length observations cover all three protocols; the date handling
is compiled only for HTTP. No request or reply is truncated. Invalid
configuration delegates before consumption; an invalid returned calendar
index frees the unqueued reply and delegates before consumption.
Kernel, verifier, image and Native base remain unchanged.

Captured checker text is stored verbatim in per-program .log.gz files.
The inet_accept log is a 4194303-byte retained tail with log_truncated=true;
the terminal memory-bounds diagnostic and failing loop are present, but
the earlier helper-call trace is absent. Its source/access attribution uses
the generated object and preserved terminal copy instructions.
metadata.json retains verdict fields and generated instruction context.
generated.log.gz retains the object's disassembly, source locations and
relocations, including the map lookup and skb_put call sites.
The existing producer host --dry-run returned0 for all3protocols before
queue submission; no new unit-test source or compiler mechanism is added.
Limits: 1accepted, 1refused program; no fully verified component, no cohort,
no new throughput, p99, reply comparisons or runtime tier-count result.
Next: producer and normal guest check of the source adjustment.
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/wmem-memcached-verdicts/verifications.json.
