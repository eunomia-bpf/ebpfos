# Inlined typed reads did not resolve a canonical global's BTF type

A typed producer and an admitted inlined body do not establish that the same source function can be independently checked at its canonical global boundary. Resolving that boundary's BTF reference is a separate compiler and linking obligation.

## What happened

The 2026-10-10 [671dc7e3 combined control](https://github.com/eunomia-bpf/ebpfos/commit/671dc7e3) retains a canonical `task_prio` global-call failure: its argument's `STRUCT task_struct` reference was ambiguous, followed by invalid caller arguments. The existing single-GS current-task KOperation with the original body inlined admitted in four processed instructions; JIT export contained the GS-relative MOV and source field read. Five valid nice/priority outputs matched a separate native guest after moving the unchanged syscall test-run routine into BPF core for CONFIG_NET=n. The earlier admitted inline load had returned test-run -524 and supplied no execution result.

Evidence: [typed-memory report](../../tests/typed-kernel-memory/README.md), [combined verdicts](../history/idioms/kernel-writes.md), and `results/u-current-task-control-20261010.tar.gz`. The native oracle uses original IR on a private source-layout task populated from `getpriority`; eBPF reads its live caller. This is bounded valid-priority evidence, with zero WK gain and no product binding adopted.

The earlier 2026-10-05 [native-alias trial](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-NATIVE-ALIASES.md) found twenty duplicate complete native record names with equivalent inspected graphs. Relaxing the compiler's uniqueness guard changed 25 BTF sections and no executable section in 73 objects. Stock KVM still admitted nine; all twenty changed failures became ambiguous reference types, including STRUCT inode. The candidate was reverted. Raw: `results/v-btf-linkage-20261005.tar.xz`. This demonstrates that graph equality in the compiler does not resolve the checker's name-based candidate set; the record does not explain why the native producer retained duplicates. The old native-boundary route is retired, while the present canonical boundary above remains open.

## Root cause

The recorded global failure concerns BTF argument reference resolution, which the inlined body does not exercise at that boundary. The report does not establish a complete cause or repair of the ambiguity; attributing it to a particular duplicate type would be inference beyond this evidence.

## Options and trade-offs

Inlining demonstrates the supported read without that call boundary, but can grow code and removes independent callee checking there. Changing the signature or trusting a scalar address would evade the failed contract and violate source/static-safety requirements. Resolving the canonical BTF relationship faithfully requires compiler/linker effort and retains separate verification and typed calls. It fits [Design P3/P4/P9](../../docs/design.md); a successful helper prototype with another diagnostic type does not prove the canonical contract. Five outputs establish no general pointer lifetime, memory-model theorem or performance result.

## Decision and rule location

The [kernel-write idiom](../history/idioms/kernel-writes.md) leaves canonical global BTF ambiguity open and holds compiler bindings. [Design Verification](../../docs/design.md) owns typed independent calls. The single-instruction diagnostic does not authorize a current-task-only product rule.

## Notice it early

Test both inlined and independently checked canonical callees, retain their separate type diagnostics, and inspect actual JIT emission. Distinguish load success from supported test-run and from executed differential cases.

## Related lessons

[Typed helper emission](typed-helper-versus-instruction-emission.md), [debug type recovery](debug-type-recovery.md), [global verification attribution](global-verification-attribution.md), [test-run support](test-run-not-execution.md).

The October15 [retained static-storage step/CSVs](../archive/experiments/u-imports/retained-static-storage-20261015/analysis.md) found that checking uniqueness only at the root accepts a pointer whose nested record has two equivalent nominal IDs. Final host controls retain direct, pointer and array ambiguities; the projector requires a unique record mapping throughout the complete graph, including annotations. It adds272 native allocation VARs without replacing existing types, advances two of12 scheduler storage functions and adds no admission in eight KVM loads. A missing write declaration and a trusted-argument rejection remain explicit. Retained image composition must carry the storage additions forward through the common builder; an earlier diagnostic image does not update a later image automatically.

The [native-section coordinate comparison/CSVs](../archive/experiments/u-imports/native-section-coordinates-20261015/analysis.md) distinguishes retained nominal graph identity from stale link coordinates: `.rodata` grew855784→1803404 bytes and2661 old offsets moved. Rebase persistent DATASEC entries only through unique real ELF allocations with exact section/type/symbol extents, checking every retained entry and refusing overlaps before adding storage. Keep complete nominal ambiguity and annotation checks. The generic encoder adds270 actual VARs; the complete12-function scheduler storage group advances1/admitted0/lost0 in15 KVM loads, then stops on a pointer field with no readable string extent. Do not repair source/native size or numeric-suffix differences by guessing. A larger BTF also changes native link relocations; unchanged input machine code does not mean byte-identical linked text.

The [computed scalar storage comparison/CSVs](../archive/experiments/u-imports/computed-scalar-storage-20261015/analysis.md) recovers119 real scalar VARs omitted for computed DWARF locations. Require a full-width identity read of one complete uniquely identified local ELF allocation, no overlapping alias, and an exact existing scalar/qualified BTF graph; use the same identity check for the source debug expression. Six representative scalar functions bind without operation changes,66 expression checks and21 retained cases pass. The complete three-function subgroup advances1/admitted0/lost0 in seven KVM load attempts; one-byte bounds remain checked. Native clock DWARF says1-stored_byte with a four-byte C type over one byte, so neither equal width nor a boolean-looking initializer permits importing it as an ordinary scalar. The repaired function next lacks trace-helper BTF at object opening; do not report verifier or execution credit for that stop.

The [bounded linker-array comparison/CSVs](../archive/experiments/u-imports/kernel-linker-arrays-20261015/analysis.md) keeps zero-sized linker labels distinct from allocations while reconstructing a complete persistent sequence from exact native ELF/BTF objects. Lower the pointer induction to a proven integer count selecting each real typed object; never fabricate one large boundary allocation. All three scheduler-class walks lose the label representation, two advance to checked-dispatch obligations, and no admission is invented. O2 removes both original loops; a separate whole-loop reader admits at121 instructions with register state, while its one-byte overrun rejects. ELF write flags are not an immutable-value proof and are unnecessary for this address-only selection; current contents and ordinary store checks remain.

The [October16 scheduler regression repair/CSVs](../archive/experiments/u-imports/scheduler-btf-finalization-20261016/analysis.md) reproduces the older uniqueness-guard trap: a compiler-only candidate changes eight failures to ambiguous kernel references and is withdrawn. Ordinary libbpf deduplication must run after the final generated descriptions, before resolving IDs. The repaired L1 encoding removes42 duplicates and retains all24325 native prototypes, tags and parameter names. The complete54-function writer-boundary class advances41/admitted7/lost0; an additional sched_cgroup_fork control admits, recovering all8 lost scheduler admissions. Exact source-write permissions still matter: removing one rq field declaration rejects at the actual store. These are scoped admission results, with no in-place execution or cost measurement.

The [PP/RT integration and CSVs](../archive/experiments/pp-process-versions/integrated-analysis.md)
repeats the ambiguity when appending one service's original prototype to a
retained image. Copying its 13-type closure preserves old numeric IDs but
duplicates common type names; the unchanged ABI checker refuses an existing
scheduler argument layout before KVM. The final C++ tool builds split BTF,
uses libbpf deduplication against an immutable base, then appends only six
new records. All74,648 old records stay identical in the seed; after native
linking only four DATASEC records change coordinates/extents. All24,678 old
FUNC records, qualifiers and contracts remain unchanged. Recursive types,
arrays, parameter tags, common-type reuse and no-output refusals have host
controls; the complete272-function rebase and subsequent KVM integration pass.
The repair preserves nominal uniqueness and the retained base's IDs. Raw
failed image/preparation and final seed remain retained.


The [October16 WK coordinate readback/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/sched-compile/storage-coordinate-readback.md) repeats the post-link coordinate trap in both completed and active catalog images: each has6115 exact persistent entries,3442 stale offsets and15 absent symbol names; all five scheduler classes retain232-byte extents but wrong offsets. Earlier nominal/FUNC/per-CPU comparisons did not cover other DATASEC coordinates. The span checker refuses, and declaration binding alone advances0 of the current13 roots. U's subsequent exact-storage encoder comparison retires only absent-name allocation cells (keeping nominal VAR IDs), restores all9557 surviving coordinates, and advances3 host storage stages with0 admission observed. Actual native relinking/registration must carry that metadata before WK can count verifier gains; same types and extents alone do not prove the link coordinates.


The [WK final-link repair/CSVs](../history/wk-runs/wk-btf-storage-rebase-20261016T123922Z.md) finds why simply rerunning the completer during a native relink retained3442 stale offsets: its input .tmp_vmlinux1 precedes final kallsyms placement. Complete allocation coordinates against the actual final linked ELF before packing the guest, using the same strict C++ encoder and preserving BTF extent, nominal IDs and all runtime code/data. The resulting matching KVM boot registers7371 IDs with0 errors;9557 final named allocations are exact. Linux strips15 module-table aliases after encoding; their actual final pre-strip allocations and unchanged containing bytes are proved separately, while final named source bindings remain unavailable. An initial all-symbol-name assertion and a nonallocated ELF-container-layout assertion are diagnostic failures, not verifier rejections. Exact-size attachment preserves runtime sections; objcopy may still rewrite nonallocated container layout. No function-admission credit follows from registration.
