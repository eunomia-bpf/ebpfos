# Actual return views through inlining: container pilots

The C++ pilot adds a source return-view carrier before ordinary inlining.
**`pid_delete_dentry` moves past load and runs in place: 37 compiled calls,
zero fallbacks, native-equal output.** `memfd_check_seals_mmap` recovers an
enclosing read but still fails its complete-function pilot on a native import.
The paired container threshold is **not met**; no rollout is authorized by
this result. [Design](../../docs/idioms/lists-container-of.md),
[outcomes](source-return-container-pilots-2d3e88d-20261006.tsv).

## Design and implementation

`ebpfos-source-return-types` uses LLVM DI and SSA APIs to attach the complete
struct-pointer return type of a direct source callee to that call's actual
result, in the caller's debug scope. LLVM can salvage its address expression
through inlining. A callee-scoped return variable alone is lost when ordinary
ADCE removes debug information for the finished callee scope. Existing retained
local/parameter nodes are merged. No executable instructions, guards, stores,
returns, attributes, BTF IDs or pointer authority are added by the carrier.

The unchanged late container consumer (`ac23a062`) checks the actual-image
native BTF graph, typed child root and exact embedded member offset. Only then
can a load use `bpf_rdonly_cast`, producing an untrusted read pointer. A source
return type is not proof of enclosing allocation, lifetime, write permission,
RCU protection or CPU instance. The original native/source contracts must
provide those properties; raw guards, stores and return addresses remain.

The producer rejects missing/incomplete source type descriptions, non-struct
returns, indirect calls, non-default address spaces and musttail calls. A view
already erased before the pipeline starts remains unavailable; Clang can treat
`always_inline` this early. The consumer keeps its ambiguous-embedding,
array/pointer-member and atomic-access exclusions. Numeric BTF IDs come from
the runtime image, never from a retained source type alone.

The optional native frontend plugin/environment inputs are orchestration in
`build_native_cohort.py`; code production remains C++. Their binaries and
environment settings join the existing Kbuild command content key. The C++
diagnostic snapshot plugin clones original frontend bodies before native entry
instrumentation, then applies the same ordinary O2 optimizer in both arms.
It does not rewrite the Linux source or the image. The native runtime uses the
original source and the generic direct-entry/binding passes.

## Real functions and observations

Both roots belong to the current **1,012-root / 2d3e88d9f** canonical set.
Compiler baseline: LLVM **18.1.3**, frozen C++ `3206638d`, the existing container
consumer, plus the candidate source-view producer. The source cuts are normal
per-translation-unit frontend bodies, not the canonical whole-LTO cuts; these
counts are a controlled pilot comparison, not a new whole-cohort census.

| Function | Control stock load | Typed stock load | Recovered read | Bound / running | Compiled calls |
| --- | --- | --- | --- | --- | ---: |
| `pid_delete_dentry` | Rejected: inode offset −72 | Admitted | `proc_inode`, child offset −72, field offset 0 | Yes / yes | 37 |
| `memfd_check_seals_mmap` | Rejected: `shmem_mapping` not allowed | Same rejection | `shmem_inode_info`, child offset −112, field offset 4 | No / no | 0 |

The original `PROC_I` result is inlined into `pid_delete_dentry` without a
surviving enclosing local. Capturing the actual source call result restores
that enclosing view. The typed object passes with **23 processed instructions**
and the stock **1,000,000** instruction limit unchanged. Its native binding is
`native_btf_id=48733`; the actual read cast names `proc_inode` ID **49862**.
The memfd cast names actual-image ID **52902**. These are image-specific IDs.

Both arms emit two objects. Fresh four-vCPU KVM loads give control **0/2** and
typed **1/2**. A third four-vCPU guest freshly loads and binds the admitted
object, then runs the same proc-dentry/memfd userspace workload before and
after substitution. It reports **37 compiled calls / zero fallbacks /
first_divergence=-1 / guest exit 0**, native-equal output. The memfd calls stay
native because its object was rejected; this workload is no memfd compilation
proof. All three completed guests use **3,072 MiB**, report four online CPUs,
and have empty console-recovery lists. Form audits report **2 objects / 4 BPF
functions / 2 published exits / zero invalid forms / zero KOperation sidecars**
in each arm. No interpreter, verifier change or hidden body is involved.

An initial loader build encountered concurrent M2 work: the shared C loader
called a new libbpf field-declaration API absent from the pinned archive. Its
link failure is retained. This pilot uses a private snapshot of the committed
`e7a2882a` loader, composer, init and report code, without changing M2's files.
The stock classifier is byte-identical, SHA-256
`e4a20c62e2a46eae253379992da8371ee0a6ea9871f83bdf065b71d5973194ac`.

Host diagnostics check unchanged executable IR, retention of original debug
nodes, idempotence, null/union/scalar return exclusions, actual O2 inlining and
one recovered read against a zero-read control. Two thousand native differential
pairs preserve returned values, guards and memory. These are diagnostics,
not in-place kernel execution evidence.

## Status by idiom

All six designs remain written; this step changes only container-read evidence.
Previously completed subsets and counts are not summed across images.

| Idiom | Design written | Pilot functions | Admitted / running | Proven subset |
| --- | --- | --- | --- | --- |
| Per-CPU | Yes | `irq_fpu_usable`, `rcu_is_cpu_rrupt_from_idle` | 2 / 2, previous step | Named current-CPU reads |
| Lists/container-of | Yes | `pid_delete_dentry`, `memfd_check_seals_mmap` | 1 / 1, this step | One enclosing read; paired proof unmet. Previous two list predicates run |
| RCU pointers | Yes | `__get_file_rcu`, `__legitimize_mnt` | 0 / 0, previous step | Unproven |
| User copies | Yes | `memdup_user`, `strndup_user` | 0 / 0, previous step | Unproven; entry failures |
| Tagged pointers | Yes | `next_uptodate_folio`, `shmem_get_folio_gfp` | 0 / 0, previous step | Unproven |
| Unions/bitfields | Yes | `free_vmap_area_rb_augment_cb_rotate`, `free_tail_page_prepare`, `tracefs_d_revalidate` | 1 / 1, previous step | One bitfield reader; paired threshold/union cases unproven |

Traversal, sentinel dereferences, writable containers and lifetime services
remain separate obligations. The memfd rejection demonstrates that recovering
one idiom does not admit a function with another unresolved operation.

## Retained execution evidence

Raw archive: `results/v-source-return-containers-2d3e88d-20261006.tar.gz`,
**53,069,826 bytes / 413 payload hashes verified**, SHA-256
`435da8c4abe43f28d1c6f852e87fdeb00bfbf8adae341b4a576bffd9a0b74b01`.
Archive readback and `gzip -t` pass. It contains exact source snapshots/cuts,
objects, ABI/entry reports, compiler binaries and source, build commands/logs,
failed loader attempt, all three guest wire/decoded outputs, native image,
ELF and config. The cited image SHA-256 is
`933b8dbf19b857402f2b40f1bd5575a68640c55a1a4cb9f17c280074a094e2a8`.
Expanded completed results are removed; the one owned kernel variant is reused.

**End counts: control 0 accepted, classes (a)/(b)/(c) 1/0/1;
typed 1 accepted / 1 running, classes 0/0/1. New whole-cohort count: unmeasured.**
