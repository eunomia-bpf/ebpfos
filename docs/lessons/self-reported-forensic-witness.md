# A runtime checksum was not an independent mutation witness

The mechanism under test cannot establish that its fault provider mutated private state merely by printing its own checksum. The observation must inspect the state the claim concerns.

## What happened

The 2026-08-15 [historical experiment-real-file-20260815T025641-0700/plan-review-round-2](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-2.md) rejected the nucleus-reported E3 checksum. [historical experiment-real-file-20260815T025641-0700/plan-review-round-3](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-3.md) retained a controller map FD and direct BPF_MAP_LOOKUP_ELEM forensic dumps after E3 was fenced. The review records a repaired observation design, not an independently executed experiment in this documentation lane.

An earlier, related [June 14 cache content review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-w4-cache-content-oracle-review.md) explicitly withheld a real content-hash-mismatch claim: userspace copied the same TSV SHA256 prefix into both expected_hash[0] and observed_hash[0]. The corrected map-dispatch fixture under `results/phase1/20260614T-w4-cache-content-map/` passed, but equal copied values only witnessed its state-dispatch setup. Independently hashing the actual selected bytes would test content integrity at extra read/compute cost; retaining the narrower dispatch claim requires no such measurement. This is a diagnosed observation limit, not a report of actual corrupted-cache acceptance.

The July 28 [service implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-implementation-review.md) found another observation-only defect: the runner checked HTTP bytes internally but wrote the expected response label into raw state. It was changed to record actual bytes from a new request, with JSON-safe encoding. The record identifies a review defect, not a guest wrong-body acceptance. An internal comparison can support bounded correctness while still leaving an independently unrecomputable raw claim; preserving the consumed bytes adds small request/record effort.

The July 30 [mdtest implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-implementation-review.md) found cache-drop success and ext4 identity represented by asserted booleans/constants. The repair retained the requested value/byte count, actual write return and errno, and fresh-mount statfs value. Host checks passed; the subsequent guest still needed to execute these operations. A declared filesystem or successful-looking flag cannot substitute for an observed syscall result, and raw observations avoid guessing environmental state without adding product identity gates.

The June 15 [structured sibling oracle](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-valid-shape-sibling-structured-oracle.md) provides a narrower raw-evidence lesson: the earlier real exact-content comparison was described mainly by a human-readable detail string. Recording observed/expected lengths and content fields made the bounded 37-byte read mechanically reviewable. Raw results/phase1/20260615T-w4-valid-sibling-structured-oracle/w4-ccache-parent-compile.jsonl retained exact-text and matching lengths. This was not discovery that no real read had occurred. The old FNV/hash fields and hard gates are historical choices; today preserving consumed bytes/syscall outcomes supports recomputation without restoring redundant checksum or provenance machinery.

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), ownership-boundary concern 3, identifies a still different declarative record: [the July parent recipe](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/mk/kvm.mk) emits namei, FUSE and custom/stackable boundary rows with printf after running only the first two matrix runners. Source inspection confirms that the custom/stackable row is an architectural description, with fixed ownership and verification booleans, rather than a measured third implementation. Keeping such a labeled description can explain design trade-offs cheaply; treating it as executed safety or cost evidence invents an observation. A real comparison needs the relevant implementation/operation, at experiment effort, while stock verification and full Linux behavior remain separate obligations. This source finding does not invalidate the actual two-runner functional observations.

## Root cause

The proposed evidence and the mechanism shared the same reporting source, so a reporting error could agree with the claim without witnessing actual state.

## Options and trade-offs

Direct inspection costs instrumentation and retained-resource handling but catches a real observation gap. Printing a checksum is cheaper and useful for diagnosis but not independent. Full Linux equivalence needs complete state/effect observations, while stock verification separately checks access safety. These forensic checks establish no latency distribution.

## Decision and rule location

[Design P4/P5 and Measurement](../design.md) owns faithful Linux behavior and differential evidence; [AGENTS.md](../../AGENTS.md) forbids promoting bounded checks to proofs. The native/BPF file slice was retired; complete compiled switching remains open.

## Notice it early

Follow the observation to the actual map bytes and hold its FD through fencing. Use a deliberately missing mutation as an oracle negative control.
