# Bitmap ranges and descriptor views — M2 join, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**63→67 configured-image functions confirmed in scoped closure tests
(67/21,462, 0.3122%).** U `e6e5b863` contributes `__bitmap_set` and
`__bitmap_clear`; V `3fd8653c` contributes `bpf_dynptr_adjust` and
`bpf_dynptr_data`. V's repeated constructor and read-only setter are
deduplicated. Thirty-four selections now retain 62,528 native/BPF paired
cases, zero differences. Independent leaf proofs establish no untested caller,
general idiom coverage or complete BusyBox subsystem.

M2 repeats both exact-object loads on the saved canonical image in fresh
four-vCPU KVM. Every selected source root remains a named verified body in its
reachable driver program. The existing `closure_evidence.join` is unchanged:
whole source/final graphs, actual loaded bodies, no external source dependency,
complete paired input groups and state observations are still required.

| Selection | Named source bodies | New unique bodies | Analyzed instructions | States: max / total / peak | Paired cases |
| --- | ---: | ---: | ---: | --- | ---: |
| Bitmap ranges | 2 | 2 | 1,153 | 2 / 60 / 60 | 1,024 |
| LOCAL descriptor views | 4 | 2 | 5,712 | 10 / 405 / 194 | 2,048 |

Both stock verifier limits remain 1,000,000. M2 performs admission-only
replays; paired execution is the producer's recorded separate native/BPF KVM
execution. There is no new differential execution or concurrent switching run.

U's original two-leaf extraction from pinned IR reproduces its retained source
bitcode exactly; source and final graphs also match byte-for-byte. The retained
object was absent at review time. Replaying recorded `llc-18 -mtriple=bpf
-mcpu=v3 -filetype=obj` on its hash-matching final bitcode reproduces the exact
recorded object hash, which M2 then loads. No producer path is rewritten.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-range-dynptr-round-20261007.tar.gz](../../results/m2-range-dynptr-round-20261007.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#range-dynptr).
