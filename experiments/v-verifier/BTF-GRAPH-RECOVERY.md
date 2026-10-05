# Native BTF graph recovery, 2026-10-05

The C++ `ebpfos-btf-types` pass now compares native import descriptions with
the matching BTF graph, rather than checking only whether a pointee exists.
Wrong pointees, lost qualifiers, incomplete records and missing pointer tags
can recover the native prototype after the actual symbol and LLVM ABI match.
Definitions retain their source prototypes. Tagged source pointers can also
seed the existing value/field analysis; unknown tags do not establish types.

The cohort repeat exposed two importer bugs. Initially empty debug records
could merge before their different members were populated. Each native record
now has a distinct LLVM debug node. Recursive callback prototypes also need a
temporary node before importing their parameters: without it, a callback could
become `void *` through a cycle. The importer now caches that temporary and
propagates unsupported graph members through already cached nodes. Callback
parameter names do not distinguish C function types. Graph comparisons share
visited pairs, preventing the exponential traversal observed in an abandoned
repeat attempt.

## Verification

Both retained tests pass:

```sh
tools/componentizer/build-btf-types.sh .build/v-btf-types
python3 tools/componentizer/test_btf_types.py --plugin .build/v-btf-types/btf-types.so
python3 tools/componentizer/test_btf_imports.py --plugin .build/v-btf-types/btf-types.so
```

They inspect real emitted BTF for wrong pointees, qualifiers, tags, enums,
arrays, callbacks, a typedef/callback cycle, and two same-name recursive
records from separate native translation units. They also check repeated-pass
stability, byte-identical executable sections, actual ABI frames, and rejection
of an unsupported declaration-tag graph reached through a cached record.
Test Python orchestrates compilers and reads results; LLVM APIs perform fixture
IR changes. No removed Python generator was restored or invoked.

## Matching-image measurement

The input is the same retained cut bitcode used by
[the preceding run](BTF-IMPORT-PROTOTYPES.md), compared against its recorded
candidate objects and guest results. There are 100 captured modules from the
101 class (a) roots; `proc_self_get_link` has no captured module. This is a
diagnostic replay of historical compiler inputs, not a fresh unified build.
The retained C++ planner `dfb3b868` removes native fentry instrumentation before
type recovery and ordinary LLVM BPF codegen.

| Result | Recorded candidate | Final candidate |
| --- | ---: | ---: |
| Compiled | 100 | 100 |
| Stock-verifier admissions | 0 | 0 |
| Class (a) | 21 | 21 |
| Class (b) | 37 | 37 |
| Class (c) | 42 | 42 |

The largest original scalar-dereference cluster has 78 captured/compiled
modules, zero admissions, and **14/32/32 (a)/(b)/(c)**; its 79th root is the
absent input. The [per-root table](btf-graph-recovery-20261005.tsv) retains
both runs' terminal messages.

The pass restores **33 import prototypes across 17 modules** and changes BTF
in **13 objects**. It records 566 pointer descriptions, 27 integer-carried
descriptions, 413 exact field accesses and two container relations. All 100
executable sections remain byte-identical to the recorded candidate. Every
module verifies on a second pass, with zero additional prototype recovery.
A final compiler replay reproduces every loaded candidate object section,
including BTF. Its binary audit covers 124 function symbols and finds zero
callx, R11 operands or invalid terminal forms. This audit does not establish
admission for programs rejected earlier by the loader or verifier.

Three real four-vCPU KVM batches load all 100 final candidates. All cases and
`F_GUEST_END` complete. Each harness returns 1 because the pinned guest exit
helper fails `ioperm` and QEMU returns 0; raw status and logs are retained.
An earlier 22-prototype variant was loaded in three additional batches with
the same 0 admissions and 21/37/42 classes. Its failed repeat check caused it
to be replaced. Those intermediate logs also retain a missing optional host
decoder error; the driver decoded their complete wire logs independently.
Only the final, repeat-stable version is the committed result.

LLVM/Clang: **18.1.3**. Stock guest: **Linux 7.1.8**, four CPUs, KVM.
Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Frozen guest libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The checker and its limits are unchanged.

Raw source/compiler snapshots, input bitcode, objects, compiler reports,
repeat checks, form audit and wire/decoded guest logs:
`results/v-btf-pointees-20261005.tar.gz`. One build directory was reused;
disposable guest filesystems and completed bitcode outputs were removed.

Recovered descriptions still supply no allocation bounds, ownership, pointer
trust or verifier provenance. The value/access metadata has no refinement
consumer, and this pass remains optional. Kernel-global/per-CPU addresses and
container bounds remain unresolved. The original 30 form repairs remain an
IR-origin compiler result, with zero admissions; this step changes no emitted
instruction forms.

**End counts: focused 100 compiled / 0 accepted; (a)/(b)/(c) 21/37/42.
Historical frozen cut census remains 892 compiled / 222 accepted, with
101/57/512 rejection classes; it was not reloaded here. V composed gain: 0.
Unified direct-entry admission and composed counts remain unmeasured.**
