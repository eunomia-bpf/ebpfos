# Equivalent JSON records produced different identity bytes

A record digest depends on serialization bytes, not just the represented dictionary. Different key orders can make equivalent producer and consumer records disagree.

## What happened

The September 8 [generated function replay record](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82/results/generated-function-field-rebind-20260908-v84/README.md) retained an initial dictionary-order certificate failure at /tmp/opencode/v84-generated-function/request-cpu1.log. Producer and consumer then used canonical sorted JSON, with a manifest-roundtrip regression. The corrected frozen replay changed one eight-byte constructor field from its old code address to the current canonical entry; 136 request tests passed, canonical BPF stayed byte-identical and no unchanged KVM rejection was rerun. This repairs a retired packaging contract; it supplies no reason to revive its certificate system.

The complete [4a8c9e82 producer/consumer patch](https://github.com/eunomia-bpf/ebpfos/commit/4a8c9e82f86c463613f936e74313cb7a6eb49d9c) defines the repaired bytes explicitly: the producer hashes the record before adding id; the consumer removes id, then both use JSON with sort_keys=True and compact comma/colon separators under the same generated-function-pointer-field-v1 domain. The [whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82f86c463613f936e74313cb7a6eb49d9c/tests/target-upstream-jit-request/test_generated_function_fields.py) serializes the record with sorted keys, parses it back and successfully replays that field. Its separate changed-field test does not recompute the digest and expects refusal, so it tests consistency with the saved record; it does not demonstrate resistance to someone able to change both record and digest. That limitation is inferred from the source and fixture, not a new adversarial run.

The [retained suite log](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82f86c463613f936e74313cb7a6eb49d9c/results/generated-function-field-rebind-20260908-v84/tests.txt) contains 136 passing request tests in 11.994 seconds, including these seven controls; 136 is not a count of independent serialization or KVM tests. The [report](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82f86c463613f936e74313cb7a6eb49d9c/results/generated-function-field-rebind-20260908-v84/README.md) names the initial dictionary-order failure's /tmp/opencode path, but this review did not recover that raw diagnostic independently. The actual-replay JSON records one constructor-field relocation. Restoring producer/consumer agreement is a host packaging repair, not evidence that the constructor executed or that a scalar became a stock-authorized function pointer.

On **2026-10-01 at 07:36 UTC**, [the successor-route removal](https://github.com/eunomia-bpf/ebpfos/commit/6c54c86127220040998dd9c4a6e83c1cac71313b) deleted the record producer in tools/component-gen/target_successor_runtime.py, its consumer in tools/component-gen/target_upstream_jit_request.py and the generated-function-field fixture. The [September producer report](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82f86c463613f936e74313cb7a6eb49d9c/results/generated-function-field-rebind-20260908-v84/README.md) names the original dictionary-order diagnostic, while the [whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82f86c463613f936e74313cb7a6eb49d9c/tests/target-upstream-jit-request/test_generated_function_fields.py) supplies the repaired sorted-manifest round trip. The October collection records retirement of this inherited packaging problem; it does not claim the missing /tmp diagnostic was recovered or that a new guest ran. The historical inconsistency was repaired and that certificate contract is closed by removal. Today's [AGENTS.md Execution evidence](../../AGENTS.md) requires a real reason for such an identity check; canonical serialization is a diagnostic technique, not authority to recreate the deleted gate. Compiled pointer/state correctness remains a separate open problem, as described in [the initializer lesson](frozen-initializer-runtime-state.md).

## Root cause

The record directly attributes failure to dictionary order. Inference: producer and consumer hashed different byte serializations of semantically equivalent fields.

## Options and trade-offs

One specified serialization is a small compatibility repair when an existing actual safety boundary consumes those bytes. Hashing arbitrary serializer output is simpler but unstable; ignoring a mismatch could hide a real changed record. Removing redundant identity machinery reduces effort where it protects no real property and matches today’s architecture. Correct source relocation still requires actual types/fields, and digest agreement proves neither Linux behavior, stock admission nor speed.

## Decision and rule location

The historical producer/consumer serialization was repaired and its certificate route retired. [AGENTS.md Execution evidence and Rule hygiene](../../AGENTS.md) excludes redundant identity gates; [Design Components/P4](../../docs/design.md) owns actual fields and faithful addresses.

## Notice it early

Round-trip the same record through the actual producer and consumer with different insertion orders. Compare decoded fields and serialized bytes separately before diagnosing changed source state.
