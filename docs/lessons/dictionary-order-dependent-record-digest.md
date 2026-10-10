# Equivalent JSON records produced different identity bytes

A record digest depends on serialization bytes, not just the represented dictionary. Different key orders can make equivalent producer and consumer records disagree.

## What happened

The September 8 [generated function replay record](https://github.com/eunomia-bpf/ebpfos/blob/4a8c9e82/results/generated-function-field-rebind-20260908-v84/README.md) retained an initial dictionary-order certificate failure at /tmp/opencode/v84-generated-function/request-cpu1.log. Producer and consumer then used canonical sorted JSON, with a manifest-roundtrip regression. The corrected frozen replay changed one eight-byte constructor field from its old code address to the current canonical entry; 136 request tests passed, canonical BPF stayed byte-identical and no unchanged KVM rejection was rerun. This repairs a retired packaging contract; it supplies no reason to revive its certificate system.

## Root cause

The record directly attributes failure to dictionary order. Inference: producer and consumer hashed different byte serializations of semantically equivalent fields.

## Options and trade-offs

One specified serialization is a small compatibility repair when an existing actual safety boundary consumes those bytes. Hashing arbitrary serializer output is simpler but unstable; ignoring a mismatch could hide a real changed record. Removing redundant identity machinery reduces effort where it protects no real property and matches today’s architecture. Correct source relocation still requires actual types/fields, and digest agreement proves neither Linux behavior, stock admission nor speed.

## Decision and rule location

The historical producer/consumer serialization was repaired and its certificate route retired. [AGENTS.md Execution evidence and Rule hygiene](../../AGENTS.md) excludes redundant identity gates; [Design Components/P4](../design.md) owns actual fields and faithful addresses.

## Notice it early

Round-trip the same record through the actual producer and consumer with different insertion orders. Compare decoded fields and serialized bytes separately before diagnosing changed source state.
