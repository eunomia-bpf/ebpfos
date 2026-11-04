# An implemented MC rule still lacked its image binding

A residual assembly instruction can mean a missing image descriptor rather
than an unimplemented instruction. Treating both as a new lifting problem
wastes compiler work and obscures the remaining typed-memory obligations.

## What happened

The [October20 scalar cohort](../../experiments/eval/hook-free-scalars-20261020/analysis.md)
initially carries canonical TZCNT descriptor33085 into the different runtime
image, where that BTF ID is not a function. Rebinding only the existing
assembly stage against the borrowed executing-image ELF selects41263 and
restores four admissions (19→23). Earlier loads and prices stay in CSV;
this is a batch image-binding repair, not a new lowering or compiler gain.

On 2026-10-10 [895fe045](https://github.com/eunomia-bpf/ebpfos/commit/895fe045)
reviewed six WK core failures. Canonical BTF lacked `local_add64` and
`local_cmpxchg64`, although the MC rules existed. Four source bodies compiled
with matching L1 `c8da94d59`; paired objects before/after the diagnostic
repair were identical. Two pointer-valued exchanges still required source
alignment and typed pointer storage. Ten host controls and 48 report tests
passed. Raw: `results/p-core-rmw-20261010.tar.gz`, with paired objects,
compiler identities, selected units and stock load logs; the
[preserved report](../history/2026-10-10-p-asm-files-rounds.md)
keeps the scoped evidence.

Stock KVM admitted none of the four: two pointer rejections, one unresolved
IRQ binding, and one entry-complexity failure without an independent body
verdict. The diagnostic shares the lowering's actual MC/constraint checks
without emitting IR. No instruction family or admission gain was added.

The active whole-image compiler analysis later measured 23 original pointer-exchange proof obligations and 22 original missing KOperation-binding obligations under the same canonical image. All 45 bodies remained uncompiled in both `001808` and `035509`; the revised messages clarify existing residuals rather than adding emitted bodies or stock admissions. Raw per-function joins are `results/wk-20261010T035509Z/compiler-clusters/obligation-audit.json.gz`, cited in [analysis and CSV](../history/wk-runs/wk-20261010T035509Z-compiler-clusters.md). Whole-image original failures fell 7,114→7,090 overall, while the largest CPU/context and indirect-target causes stayed unchanged. The two auxiliary rows excluded from this original-only count are recorded in the per-function scope lesson.

WK's October 11 [committed descriptor image readback and CSV](../history/wk-runs/wk-typed-store-image-675d31bd1.md) initially expected `ebpfos_kprog_percpu_read*` and cache-operation names as ELF function symbols. Its six-name assertion failed although the build succeeded. The source uses that prefix for registration sets/descriptors; the actual kfuncs are `bpf_ebpfos_kop_percpu_read8/16/32/64`, `bpf_ebpfos_kop_wbinvd` and `bpf_ebpfos_kop_wbnoinvd`, all present in the completed ELF. Both the failed host check and corrected source-derived lookup are compressed beside the analysis, with complete symbol output. This is a diagnostic namespace error, not an absent image binding, compiler refusal or guest verdict. Match the source declaration and actual descriptor/BTF lookup rather than inferring a missing operation from a registration-name spelling.

The [October 11 FS-base descriptor-image readback and CSV](../history/wk-runs/wk-typed-store-image-600dcfda3.md) builds committed pin `600dcfda3` with unchanged configuration and verifier budgets. Its actual ELF contains all four original-per-CPU read, both cache-control and both FS-base read descriptor symbols. The completed host build took 389.872 seconds; it supplies no guest verdict. U's GS-store commit `10cd39cd2` landed during this build and is absent from that pin. Neither its source-level rule nor this completed image can grant a verdict for the later descriptors: the next applicable snapshot needs its matching image/BTF. The current complete stock/L1 pair and sole frozen full controller remain separate.

WK then [built and read back that matching GS-store image, with CSV](../history/wk-runs/wk-typed-store-image-10cd39cd2.md). Committed pin `10cd39cd2` adds the four 8/16/32/64-bit immediate-store descriptors to the previous eight symbols. All twelve occur in the actual ELF; the committed generic store source is present and the uncommitted private storage fixture is absent. The 394.965-second host build retains unchanged configuration and all three stock budget constants, and replaces the previous refresh request. This closes image preparation, not a compiler/admission measurement: the current frozen controller and its queued plugin replay finish before compiling against the new descriptor BTF.

## Root cause

The immediate-port check on 2026-10-10 found a second missing-binding source:
WK's frozen discovery plugin knew only 62 of the matching L1 image's 68
descriptors. Restoring that binary did not restore the newer IN/OUT catalog.
Both comparison arms then used current discovery against the same BTF; 27
originals gained compilation and four gained named stock admission, with
1,024 matching KVM family pairs. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md)
cite `results/p-port-immediate-20261010.tar.gz`: `incomplete-bindings/`,
`all-120.log` and final scoped logs. This is scoped evidence, not WK's delta.

The old generic residual-assembly message did not distinguish missing
lowering, absent KOperation binding and missing pointer authority. A rule
implemented in the compiler does not put its descriptor in every image;
a scalar descriptor also cannot supply pointer-storage authority.

## Options and trade-offs

Reimplementing an existing opcode is costly and cannot add an absent image
contract. Selecting a matching L1 image/BTF preserves the intended operation
but requires actual binding and compilation against it; old objects cannot
be assumed compatible. Shared diagnostic queries cost modest compiler work
and keep failure explanations aligned with the lowering without runtime
cost. Adding permissive pointer casts or a native call substitute would
evade the unsolved semantics. [Design P1/P3/P4](../../docs/design.md) requires a
single-instruction contract, faithful effects and stock acceptance separately.
This experiment measures no runtime speed or full-image gain.

## Decision and rule location

[The assembly requirements pass](../../tools/componentizer/plan/asm_inline_requirements.h)
uses the actual lowering queries; [Design Compilation](../../docs/design.md) and
[AGENTS.md](../../AGENTS.md) own the architecture and unchanged verifier.
Pointer-valued exchange remains blocked rather than acquiring scalar
authority. This improves diagnosis, not admission policy.

## Notice it early

WK's October 11 [register-store image readback and CSV](../history/wk-runs/wk-typed-store-image-9aa2fda47.md), raw `results/wk-typed-store-image-9aa2fda47/`, extends this recurrence. U's register-valued GS stores require four distinct `percpu_regstore` descriptors absent from the earlier immediate-store image. The clean committed `9aa2fda47` build contains all 16 expected operation symbols, excludes the private store fixture, and retains the canonical configuration and the three stock budget constants. Its actual host build took 19.77 minutes alongside the full KVM batch; this is neither an isolated timing comparison nor a new guest admission. The sole controller queues that matching BTF/image after baseline and single-plugin timing publication instead of applying the new compiler bindings to the older image.

Check the image's actual descriptor name/type, the applicable MC rule and
source operand contract independently. Compare paired emitted objects when
a claimed repair only changes messages. Keep driver failures unmeasured
when the original body's independent check never starts.

## Related lessons

[Descriptor identity drift](descriptor-id-drift.md),
[immediate ports and unused DX inputs](immediate-port-unused-register-input.md),
[assembly backend residue](assembly-backend-residue.md),
[typed-memory model](typed-memory-model.md),
[source alignment versus verifier storage](source-alignment-versus-verifier-storage.md),
[first failure attribution](first-emitted-failure-attribution.md).

The [October17 WK frontier intake/CSV](../../experiments/wk-whole-kernel/callee-closure/native-binding-refusal.csv) repeats this distinction after successful source compilation:`perf_sample_event_took`reaches four real normal/forced first/second load refusals at processed0,not an opcode or pointer-verification stop. Execution-image BTF resolves41180 to the existing`bpf_ebpfos_kop_percpu_area_regstore64`;its descriptor is unavailable in this replacement context. The independent`perf_sched_delayed`entry links/restores successfully. No new KOperation,registration flag or unchecked substitute is introduced. Raw:`results/wk-callee-closure-20261017T162604Z/runtime-frontier/`;all instruction limits remain1,000,000.

The [exact-image October17 readback](../../experiments/wk-whole-kernel/image-registration/filter-attribution.csv) refines this recurrence:both actual image filters require `RAW_TRACEPOINT` (17),while the unchanged entry loader uses `TRACING/TRACE_REPLACE` (26). Descriptor lookup includes context filters;its null result yields the same “not registered” message for filter denial and missing registration. Do not infer absent initialization from that text alone. Compressed disassemblies in `results/wk-image-registration-20261017T170822Z/filter-attribution-*.json.gz` corroborate the source filter in both images. Registration completion remains unobserved;no filter is broadened,no guest rerun or gain is claimed.

The [RT retained-function batches](../../experiments/rt-live/unicode-batches-20261020/analysis.md) found the same omission after rebasing: the target image supplies `ud2_terminal`, but an older source table cannot name the compiler-added NULL exit. Completing instruction bindings against target BTF restores preparation (1→4 objects) without granting admission: three Unicode objects still fail real array checks. Running the full original binding pass again would erase source-proven `current_task`; the completion mode instead retains already rebased producer bindings, checks their target identities, rechecks known instruction prototypes, and adds matching target descriptors without repeating source/CPU rewrites. Stale-ID and incompatible-prototype controls fail as required; fresh credential entries still execute in KVM. The linked CSV preserves the preparation failure and separate execution results.

The [late frame-completion repair/CSV](../../experiments/p-asm-files/frame-completion-20261024/analysis.md) finds another stage boundary: completion added newly available frame descriptors after image linking but returned before the existing intrinsic lowering. Running that lowering in completion mode advances eight comparable Linux units and three cold entries; nine earlier source-control refusals and seven incompatible storage layouts remain outside the comparison. The KVM fixture matches 1,024 native frame/call-site relations and still rejects raw frame dereferencing; supported descriptor discovery supplies neither memory capability nor a Linux-body admission.
