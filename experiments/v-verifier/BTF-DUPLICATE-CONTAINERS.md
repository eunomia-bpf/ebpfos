# Duplicate native container records, 2026-10-06

C++ LLVM/libbpf rule `cdd06953` recovers enclosing read views when multiple
native BTF IDs describe the same complete storage graph. Paired stock KVM
loads remain **790 built / 22 accepted**: **zero additional functions pass
load or run composed**. First-failure classes (a)/(b)/(c) change from
**69/45/654** to **65/45/658**. Four first container errors clear, revealing
later failures; these are not admission gains.

## Generic recovery rule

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

## Paired measurement

The protected completed 6531 cut contains **1,006 roots**. Both arms freshly
compile the **39** remaining container targets from identical retained source
cuts. Their input hashes match the preceding [inlined-parameter replay](BTF-INLINED-CONTAINERS.md).
The other **967 build outcomes / 751 emitted objects** are explicitly reused;
all restored object hashes match the recorded census. Both arms freshly load
all 790 objects. This is not a fresh whole-cohort build or IR extraction.

Both recipes retain the protected `db39f5fc` pipeline and the same existing
native pointer read consumer. The pre-entry enclosing-read and late type
plugins change together from their recorded implementations to `cdd06953`.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 69/45/654 | 65/45/658 |
| Container / scalar first failures | 39 / 24 | 35 / 24 |
| Container reads typed / target roots with reads | 14 / 5 | 30 / 8 |
| Container views | 20 | 43 |
| Target functions accepted | 0 / 39 | 0 / 39 |

Sixteen additional reads change executable sections in four objects. All
four first container errors clear:

- `dequeue_entities`: the `sched_entity` offset 640 rejection becomes
  `calling kernel function update_curr is not allowed`.
- `remove_entity_load_avg`: negative `sched_entity` offset −108 becomes
  `calling kernel function __update_load_avg_blocked_se is not allowed`.
- `vma_interval_tree_augment_rotate` and `vma_interval_tree_insert_after`:
  the `rb_node` offset 24 read rejection becomes a captured verifier log
  ending at a 64-bit store at offset 24. The unchanged classifier labels
  those terminal messages `other_verifier_or_interleaved`; the captured
  messages alone do not identify a more specific store failure.

No other terminal diagnostic changes. The [complete table](btf-duplicate-containers-6531-20261006.tsv)
retains every build, verdict, class, cluster and raw message. All targets
remain unadmitted. Scalar targets are reused and unchanged this round.

Real composition binds the unchanged 22 admitted objects, exercises **21
clean providers**, executes **4,643 compiled calls / zero fallbacks**, and
finishes with successful native-equal BusyBox output. `tracefs_d_revalidate`
is not exercised. Composed gain is zero.

Both read-only instruction audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**, with zero indirect calls,
reserved-register operands or invalid terminals. The legitimate native
fatal-bug no-return terminal remains identified by its native BTF flag.
The prior IR-origin fixes for the original 30 invalid forms remain in force.

Host fixtures recover all seven positive reads for exact and recursively
duplicated native records, reject differing nested layouts and declaration
tags, and retain address, guard, store, atomic, volatile, ambiguity, ABI and
idempotence checks. The initial recursive fixture lacked a complete native
record; its failure is retained and the fixture corrected. Nine parameter
regressions, eight pointer-consumer cases and 2,000 native differential
inputs pass. Host checks are diagnostics; execution counts above come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, protected runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. At most four compile
workers are used; no kernel build, LTO link or whole-IR extraction occurs.

## Raw evidence and disk

`results/v-duplicate-containers-6531-20261006.tar.gz` contains effective
recipes, 78 newly emitted objects, pass artifacts/sources, compiler logs,
host tests and origin diagnostics, all three guest transcripts, form audits
and the complete table. Earlier V archives supply reused objects, the
protected compiler and exact source cuts; this archive retains their hashes
instead of duplicating IR. Archive: **3,614 files / 23,876,696 bytes**;
SHA-256:
`9d2d8fe95f1d1ce9ac2b502b4e7727a4d5cf22bf27bdc7310a6f1c9fa8e95429`.
Every file is content-hash checked after packing and `gzip -t` passes.
Completed owned variants and expanded results are removed. One active V
build root (153 MiB) and the 65 retained source cuts remain.

**End counts: 22 accepted; classes 65/45/658; 21 clean composed; gain 0.**
