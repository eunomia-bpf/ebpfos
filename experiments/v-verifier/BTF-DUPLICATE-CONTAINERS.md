# Duplicate native container records, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

C++ LLVM/libbpf rule `cdd06953` recovers enclosing read views when multiple
native BTF IDs describe the same complete storage graph. Paired stock KVM
loads remain **790 built / 22 accepted**: **zero additional functions pass
load or run composed**. First-failure classes (a)/(b)/(c) change from
**69/45/654** to **65/45/658**. Four first container errors clear, revealing
later failures; these are not admission gains.

LLVM API inspection found two source-matching BTF records each for
`vm_area_struct` (60614/60615), `task_struct` (56703/56704), `dentry`
(37741/37742) and `inode` (45589/45590). The enclosing-record analysis
previously rejected every second matching ID, even when their native storage
graphs agreed. The source record and member-origin facts consequently could
not produce an enclosing read view.

The analysis now retains the first source-matching ID only if every further
match has the same full native storage graph. The recursive comparison checks
record names, sizes, member names and offsets/bitfields, arrays, integer and
enum descriptions, qualifiers, type tags, callback types and declaration
tags with their component indices. Differing nested layouts or tags remain
ambiguous. Available source layout and tags must still match; source forward
declarations do not justify ignoring differences between complete native
graphs. Function prototypes and pointer facts retain their existing native
identity rules. An initial missing-tag hypothesis was rejected; no missing-tag
relaxation was added.

This is the **experimental opt-in** enclosing-read consumer. The existing
exact embedded-member and accessible-field checks still apply. Stock
`bpf_rdonly_cast` types only the read address; raw guards, stores, returned
values, atomics and volatile semantics are preserved. Storage equality does
not establish allocation provenance, trust, per-CPU authority or writable
ownership. The default recipe, kernel, verifier limits and upstream classifier
are unchanged. No source/IR text matching, ELF rewriting or deleted Python
generator is used.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-duplicate-containers-6531-20261006.tar.gz](../../results/v-duplicate-containers-6531-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-duplicate-containers).
