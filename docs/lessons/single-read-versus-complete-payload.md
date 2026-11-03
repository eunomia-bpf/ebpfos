# One read did not establish complete payload contents

A successful read may return only part of a regular or FUSE file. Comparing one returned chunk without reaching EOF can omit trailing data or confuse short I/O with complete contents.

## What happened

The July 30 [XDG source-oracle implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-application-file-sharing-source-oracle-rq1-implementation-review.md) found both controllers used one read instead of reading through EOF. The [repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-application-file-sharing-source-oracle-rq1-implementation.md) made both arms consume the full payload; [formal review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-application-file-sharing-source-oracle-rq1-formal01-result-review.md) then retained exact complete 27-byte comparisons in three KVM boots under results/experiments/application-file-sharing-source-oracle-rq1/20260730T-xdg-source-formal01/. The initial defect was found by review, not an observed accepted trailing-byte mismatch.

## Root cause

The adapter treated one I/O return as the entire file contract and did not observe the end boundary.

## Options and trade-offs

Loop through EOF with explicit short-read/error handling and compare full bytes/length, at bounded I/O effort. A fixed-length record can use an exact-length protocol but still needs a deliberate rule for extra bytes. Metadata or one-chunk checks have narrower scope. Today’s compiled Linux must preserve ordinary short-I/O behavior; stock safety alone cannot establish complete content equality. These small correctness probes measured no runtime speed.

## Decision and rule location

The historical source and policy controllers used complete reads. [Design P4 and Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own the actual byte contract.

## Notice it early

Test a file with matching prefix and extra trailing bytes, plus short reads and an error after a partial read. Require the declared complete content or an explicit I/O failure.

The [October27 V PTY packet readback/CSVs](../../experiments/v-linking/tty-discipline-execution-20261027/analysis.md) retains two failed full-binding attempts. Byte diagnostics in the second observe an 11-byte read: one DATA header plus `tty-output`, while the consumer expected the header plus all 12 converted output bytes including CR/LF. The logged errno38 was stale and does not explain a successful short read. Linux packet mode prefixes every data read, so concatenating raw read buffers would insert extra zero bytes. The userspace consumer now checks each DATA header and compares all payload fragments against the complete 12-byte expectation; five-byte read buffers deliberately require at least three reads. Canonical records and their two EOF cases retain separate checks. The earlier unlabelled mismatch alone does not isolate its exact byte count, and the 88-round native diagnostic did not reproduce it. Kernel bodies, bytecode, verifier limits and switching rules do not change. Final KVM results, exact failed bytes and per-window fragment counts are recorded next to the linked analysis.

The [October27 Unix stream control/CSV](../../experiments/archive/wk/wk-component-unix-stream-20261027/analysis.md) sends three bytes with SCM_RIGHTS and sixteen more separately. All five native cases observe a three-byte recvmsg plus one completion read and verify the full nineteen-byte payload, passed pipe identity and FD_CLOEXEC. The stream consumer handles EINTR and completes the declared length; the existing sequenced-packet mode still passes its thirteen checks. Only the userspace measurement program changes, with no added instruction or check in a Linux version.
