# Complete private pointer-clearing bodies — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic C++ write analysis now enumerates complete zero-valued BTF pointer
fields, keeping the original store or memset. Both selected source functions
are complete singleton closures from the configured canonical image.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `pidfs_prepare_pid` | 1 | 1 | 1 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 |

Before this rule, the same extracted IR stops at `write is not an exact scalar
BTF field`. After it, the exact source prototypes and bodies remain as static
members of one compiled fixture program. There are two direct compiled calls
and zero external source implementations. The write contract records three
scalar fields and three pointer clears: `pid.ino`, `pid.stashed`, `pid.attr`,
and `bpf_dynptr_kern.data`, `.size`, `.offset`. The source store/memsets,
alignment and ordering remain unchanged. No kernel or verifier change is made.

Fresh canonical four-vCPU KVM admission reports **5,977 analyzed instructions**
(unchanged 1,000,000 limit), three JIT subprograms and 752 JIT bytes. The loader
reads the actual admitted kernel BTF and records both source bodies and the
driver. Separate four-vCPU native/BPF guests execute **1,024 paired cases with
zero differences**, comparing all cleared fields, guards and unrelated pid
bytes. The descriptor begins with NULL or a real non-owning pointer to a live
private stack word; that word stays unchanged. Pid construction starts with
NULL pointer cells, varied `ino`, and deterministic unrelated bytes whose
pointer representations are neither interpreted nor dereferenced.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-null-writes-closures-20261007.tar.gz](../../results/u-null-writes-closures-20261007.tar.gz), `results/u-null-writes-closures-20261007/repeat`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#null-write-closures).
