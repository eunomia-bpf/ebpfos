# Source record type recovery, 2026-10-05

The C++ BTF analysis previously matched source records and typedefs by name
and storage size. That assigned a native type to different same-size fields
and dropped valid descriptions when several native translation units defined
the same record name. Source records and aliases now require a unique match
of their full native type graph. Typedefs cannot bypass the record comparison.
This changes descriptive analysis, not verifier provenance or authority.

The source-only regression reproduces the erroneous field description with
the recorded previous plugin. Its alias case also reproduces the bypass in
the intermediate record-only fix. All eight final cases pass: matching and
wrong layouts, direct and typedef-wrapped pointers, with one and two native
translation units. Tests inspect LLVM metadata structurally, repeat the pass,
and compare executable bytes. The existing native import, emitted-BTF,
recursive graph and argument-frame regressions also pass. Python only
orchestrates tests and reads results; no removed producer was restored or run.

## Pinned cut measurement

This replays the same retained historical cut inputs as
[the previous measurement](BTF-GRAPH-RECOVERY.md), using its recorded objects
and decisions for comparison. Of 101 selected class (a) roots, 100 have
captured bitcode; `proc_self_get_link` remains absent. The frozen C++ planner
`dfb3b868` retargets native instrumentation before the type pass and ordinary
LLVM 18.1.3 BPF codegen. This is not a new unified pipeline census.

| Result | Recorded | Final |
| --- | ---: | ---: |
| Compiled | 100 | 100 |
| Stock-verifier accepted | 0 | 0 |
| Class (a) | 21 | 21 |
| Class (b) | 37 | 37 |
| Class (c) | 42 | 42 |

The largest original scalar cluster has **78 compiled / 0 accepted;
(a)/(b)/(c) 14/32/32**, with one absent input. Every loaded object's sections,
including BTF, match the recorded object. The final source replay reproduces
all loaded sections. A second type pass on all 100 modules verifies, recovers
zero additional prototypes and retains identical description counts. The
124-function form audit finds zero callx, R11 or invalid terminal forms.

Descriptions change in 23 modules. `__dequeue_signal` gains four pointer
descriptions and one field description through disambiguation, but still
fails the prohibited pointer XOR. The overall counts become 346 pointer,
15 integer-carried, 272 field and zero container descriptions, versus
566/27/413/2 previously. The 33 restored import prototypes remain unchanged.
Skipping unmatched graphs accounts for the net reduction; these counts are
analysis coverage, not verified accesses.

Both the record-only intermediate and final alias-aware compiler are loaded
in three real four-vCPU KVM batches each. All 200 cases and six guest-end
markers complete, with zero admissions and identical terminal decisions.
All harnesses return 1 because the pinned exit helper fails `ioperm` and QEMU
returns 0; raw wire logs and statuses are retained. The stock Linux 7.1.8
checker and its limits are unchanged. Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
frozen guest libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

Raw inputs, compiler/source snapshots, regressions, comparisons, repeats,
audits and guest output: `results/v-btf-source-records-20261005.tar.gz`.
[Per-root table](btf-source-records-20261005.tsv). One build directory is
reused; disposable build and guest filesystem outputs are removed.

The pass remains optional. Descriptive metadata has no verifier refinement
consumer; the main typed binding, container allocation and kernel-global/
per-CPU provenance problems remain. The original 30 invalid-form repairs
remain at their IR origins, with zero admissions.

**End counts: focused 100 compiled / 0 accepted; classes 21/37/42.
Historical frozen cut census 892 compiled / 222 accepted; classes
101/57/512, not reloaded here. V composed gain: 0. Unified direct-entry
admission and canonical composed execution remain unmeasured.**
