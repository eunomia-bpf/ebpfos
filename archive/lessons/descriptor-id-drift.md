# Stale BTF IDs could bind the wrong KOperation

Numeric BTF function IDs are local to an image. Reusing a frozen object against a rebuilt image can resolve an old KOperation ID to a different function.

The [October15 RT transport rebuild/CSVs](../../experiments/rt-live/transport-analysis.md)
exposes storage coordinates as a separate image-dependent input. Resolving all
79 instruction uses by symbol clears the read-only ID audit, but the native
per-CPU area changes from159104 to159040 bytes. Permission relocation refuses
the complete842-row table without emitting a prefix. A distant enum extension
behind pointers does not change the root's write permissions; the containing
storage layout, source offsets, qualifiers and native pointer targets remain
the relevant boundary. Thirteen host controls check that distinction. The
component still needs source emission with the execution image's typed-global
and symbolic per-CPU bindings. Twelve KVM metadata-copy controls and successful
separate native BusyBox workloads do not establish source execution, a native
entry ABI or a call-cost improvement. Raw: `results/rt-scheduler-transport-20261015-03/`.

The [October13 initializer control/CSV](../archive/experiments/u-imports/initializer-field-effects-20261013.md)
hits the same ID-domain distinction without an image rebuild. Its first
`bpf_obj_new_impl` request uses target-type relocation for a program-local
child and resolves to0; KVM rejects because the allocator requires a struct.
Using the local type-ID relocation (`__builtin_btf_type_id(...,0)`) passes,
and2048 complete records match separate native Linux. Kfunc function IDs and
local allocation type IDs belong to different BTF objects. Retain the failed
object and diagnostic; no admission or execution belongs to that first load.

## What happened

The October 29 VERIFY2 Native-call follow-up compiled fresh source objects but
ran an optional target resolver against the reference-image BTF. Its numeric
attach IDs were then used in two different execution images. Body checking
could pass while cold binding failed with `EPROTOTYPE`; those failed setup
records supply no function gain. The corrected setup takes the shared
compiler outputs before that image-specific resolution and uses the existing
loader’s name lookup in each guest. No new identity gate or target policy is
added. Raw failed and corrected attempts stay in
`results/verify2-native-calls/transitive-class-{before,after}/` and
`transitive-class-names-{before,after}/`.

The [October16 RT used-descriptor replay/CSVs](../../experiments/rt-live/descriptor-analysis.md)
finds the complementary missing-row case: the typed current-task producer
retains its source FUNC ID but the scalar binding table deliberately excludes
it. Lowering can delete the original global, so ten retained scheduler units
stop at image linking. Record the selected producer row while its complete
source-object check is available. For older emitted uses, resolve missing
identity through their actual source-image descriptor FUNC, preserving target
prototype/payload/byte checks and normal verifier admission. Explicit contrary
rows and ordinary native FUNC IDs still refuse. All ten advance, six join224
residents in real KVM, and one ambiguous cpuidle_driver pointer still refuses.
A name or recovered table row supplies no pointer, lifetime or write authority.


P's [clean typed-store image recheck](../../experiments/p-asm-files/BATCH.md)
and [CSV](../../experiments/p-asm-files/typed-store-asm-20261010.csv) use fresh
descriptor discovery and compilation against `094d11884`, without replaying old
load objects. All 120 MC statuses and the ten selected compilation outcomes
remain unchanged; two existing safe-MSR global bodies retain admission in KVM.
Equal descriptor counts did not justify reusing the prior image's objects.
Raw: `results/p-typed-store-asm-20261010/`; no new differential execution.

The 2026-10-01 implementation revision at [522f8519](https://github.com/eunomia-bpf/ebpfos/blob/522f851966ca46d9b6a07700bf7c7c534a1cceb1/docs/implementation.md) retained a prediction that raising the instruction-budget constant would rebuild the image with no BTF layout change and leave IDs 27631/27632 valid. Its later evidence in the same whole document contradicts that prediction: the rebuilt image changed `bpf_ebpfos_kprog_bounded_memset` from 27631 to 27632. The regenerated request used 27632 and the historical binding check passed. Raw: results/successor-gate-ab7bbbc2b-shift-20260930/kvm-compiler/stdout.log:195 and results/successor-gate-ab7bbbc2b-4M-20261001/kvm-compiler-run.log. The [05:37 UTC commit body](https://github.com/eunomia-bpf/ebpfos/commit/522f851966ca46d9b6a07700bf7c7c534a1cceb1) explicitly records the renumbering. No wrong-operation execution is reported for this pair; the aggregate still rejected a scalar dereference under a modified 4M budget. Those historical budget and bounded-memory changes are retired mechanisms, not today's stock-admission evidence.

The [unified round history](../history/m2-busybox-unified-rounds.md) and [M2 archive](../history/2026-10-10-m2-busybox-set-rounds.md) record `flush_tlb_one_user` carrying an old INVLPG ID 29797 that later named `cmp_mask`. One round’s wrong-descriptor raw admission was explicitly not a semantic gain; another rejected EINVAL before instruction verification. [U archive](../history/2026-10-10-u-imports-rounds.md) records 127 frozen objects with stale IDs after rebuilding registrations. These are October 2026 matching-image lessons.

The same failure was observed before October. On 2026-09-19 [e947950b](https://github.com/eunomia-bpf/ebpfos/commit/e947950b) records a rebuilt kernel turning old ID 23563 into bpf_dynptr_write instead of the intended KOperation. On 09-20 [68a16395](https://github.com/eunomia-bpf/ebpfos/commit/68a16395) found the request’s recorded kernel hash matched while its header still carried a stale ID naming a FUNC_PROTO. [4be1e33b](https://github.com/eunomia-bpf/ebpfos/commit/4be1e33b) found another stale ID that named a valid FUNC with the wrong semantics. Resolving the actual name/type and header-to-call binding addressed these observed defects; a matching identity label or merely any FUNC did not. Historical preflight audits do not authorize today’s retired provenance gate machinery.

The 2026-10-10 U control,
[6e1e4d20](https://github.com/eunomia-bpf/ebpfos/commit/6e1e4d20),
also separates missing image descriptors from an
unimplemented lowering. WK's canonical image lacks the frame descriptors;
104 frozen rows stop at RETURNADDR. With the same frozen passes and clean
L1 image #32 (`c8da94d59`, canonical configuration), three core bodies emit.
Four-vCPU KVM resolves actual descriptor IDs 28053/28022, admits and executes
both scalar observations, and rejects both attempted dereferences. JIT output
contains the specified MOV instructions. Raw: `results/u-frame-image-20261010.tar.gz`.
This is neither source-PC equality nor a WK admission gain; selecting this
image requires fresh bindings and compilation, not reuse of canonical objects.

On 2026-10-10 P compiled the BTC family against its new L1 BTF but accidentally selected the canonical image for eBPF execution. Stock KVM rejected `kernel btf_id 32672 is not a function` before executing any case. Selecting the matching L1 image passed 1,024 separate native/eBPF pairs; the native oracle stayed in canonical Linux. Raw failed and corrected logs remain in `results/p-btc-20261010/differential-image-mismatch/` and `differential/`, summarized in the [P CSV](../../experiments/p-asm-files/btc-20261010.csv). A correct compilation BTF does not select the execution image automatically.

The September 8 [per-CPU store review](https://github.com/eunomia-bpf/ebpfos/blob/f46c9103/results/canonical-percpu-store-execution-20260908/review.md) already exposed configuration-bound kfunc IDs: v62 used the networking-enabled diagnostic kernel and failed at zero processed instructions because a changed BTF ID was not the registered KOperation. The request rebuilt for the matching compiler kernel in v63 progressed to the actual scalar current-task rejection after 472 instructions. Raw adjacent results/upstream-jit-busybox-compiler-20260908-percpu-writes-v62/ and -v63/ are distinct attempts. Resolving the actual interface against the booted configuration preserves its identity; numeric ID reuse cannot grant a call or justify a new redundant product gate.

The October 5 [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md) distinguishes the earlier wrong-operation admission from the later cmp_mask rejection. Producer d93 encoded INVLPG 29797 and compiler_barrier 29794; the rebuilt 6566 image used INVLPG 29800 and compiler_barrier 29797. Loading the unchanged flush_tlb_one_user object on 6566 returned LOAD_RESULT 0 after eight verifier instructions, but its old INVLPG operand now selected compiler_barrier. No provider was bound or executed. The [whole a306 update at fb16b8db](https://github.com/eunomia-bpf/ebpfos/blob/fb16b8db9b850bcd6164b7b70350175e08f45bbf/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md) identifies a306's old 29797 as cmp_mask, with EINVAL and zero processed instructions. Raw: results/m2-repin-6566-20261005/current/ and results/m2-repin-a306-20261005/current/flush_tlb_one_user.log. These are different rebuilt images and different outcomes, not one wrong operation accepted and later executed. The [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md) retains another unchanged 758-object comparison: 983 and c775 each admitted nineteen, while all 26 operation-permission first failures became nonfunction-BTF failures. Objects still encoded instrumented a306 IDs 33675/33672/33674 against c775's 33032/33029/33031. Raw: results/m2-repin-c775-20261005.tar.gz, including descriptor-movement.json. Equal totals did not establish stable bindings or improved permissions.

The [whole September 19 repair](https://github.com/eunomia-bpf/ebpfos/commit/e947950bdb1b69bef143d4c0b683bab8a4dc63b3) records three bounded-memory loads failing with errno 2 and zero processed instructions. The frozen image at 00:50 resolved against vmlinux b58c3581… with IDs 23563/24204; the rebuilt 01:06 image 18c2a7b9… used 23565/24206. The former terminal-operation number now named bpf_dynptr_write. This was a build-order mismatch before body checking, not a new memory-proof rejection. The runner patch compares the propagated source-image hash with the vmlinux selected for boot and refuses mismatches before creating a run directory; absent fields bypass that check for old requests. The patch/body reports the negative host check, not a new successful guest or proof that all header bindings were current. The later September 20 counterexamples above show why the label was insufficient.

Once the image mismatch was closed, [6ba1e5e7](https://github.com/eunomia-bpf/ebpfos/commit/6ba1e5e7afdac688032418f0cb199abbf41708b0) attributes 471 processed instructions and a scalar-destination rejection to `results/upstream-jit-bounded-memory-auth4-kvm-20260919/stdout.log`. Passing registration only exposed the [different memory obligation](../history/lessons/arena-confinement.md); it did not repair it. The old diagnostic kernel carried the bounded-memory KOperation changes, so this is not a claim of admission under today's unchanged stock limits and permitted substrate.

## Root cause

Inference: numeric identity was treated as a stable API across image changes. Type/prototype and actual descriptor binding were the relevant semantics.

The October 1 prediction inferred stable numeric IDs from the absence of a source struct/enum change. The actual inventories establish that implication was false in this rebuild; they do not diagnose which build detail changed the numbering. A declaration's apparent stability does not establish the integer assigned to it in another image. [Prediction and observed correction in the whole implementation revision](https://github.com/eunomia-bpf/ebpfos/blob/522f851966ca46d9b6a07700bf7c7c534a1cceb1/docs/implementation.md).

The actual inventories explain the semantic failure: a valid registered function at the old integer was a different operation. Later integer reuse named another function or a nonfunction record. Stock rejection or acceptance checked the bytes and bindings it received, without establishing that the producer intended that instruction. No verifier weakening or executed wrong-operation behavior is asserted. [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole a306 update at fb16b8db](https://github.com/eunomia-bpf/ebpfos/blob/fb16b8db9b850bcd6164b7b70350175e08f45bbf/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md).

## Options and trade-offs

Frozen numeric IDs are cheap within an unchanged image but invalid across rebuilds. Resolving descriptors through actual BTF/name/prototype at compiler preparation costs orchestration and can expose missing operations honestly. A checksum-only label cannot repair the wrong binding. This check catches an observed semantic bug and fits P1/P4; it must not become a redundant runtime provenance gate or a performance claim.

Reloading old bytes cheaply measures compatibility diagnostics but may test a different instruction or fail before body verification. Regenerating the small operation inventory and compiling against the final instrumented image costs preparation/codegen work and preserves actual Linux instruction semantics without copying canonical images. Patching ELF operands after compilation would lose that source-to-operation correspondence and is outside today's compiler path. A name/count label alone cannot repair the binding. These controls measured no runtime cost; permission changes and numeric drift must remain distinct under [Design KOperations and Measurement](../../docs/design.md). [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md).

Freezing IDs after the final kernel build preserves the intended call without changing Linux or stock checking, at rebuild/preparation cost. Refusing a known mismatched image before boot saved an otherwise wasted diagnostic cycle, but the optional old field and later stale-header failures bound what that comparison established. Resolving the actual encoded operation in the final image is the relevant semantic check; adding labels or redundant signatures cannot replace it. No timing benefit was measured beyond the attributed avoided boot. [September repair and its compatibility behavior](https://github.com/eunomia-bpf/ebpfos/commit/e947950bdb1b69bef143d4c0b683bab8a4dc63b3).

## Decision and rule location

WK's prepared stock/L1 workflow now freezes the compiler artifacts but
recompiles each arm against its matching descriptor BTF/image. Both original
verdicts and named gains/losses are retained; the image delta includes other
L1 changes and is not isolated typed-store attribution. The [comparison
host control/CSV](../history/wk-runs/wk-20261010T073245Z-kernel-comparison-controls.md)
records 99 passing host tests and a refusal to label the actual two stock
rounds as a stock/L1 pair. U's rule and decisive control were still unfinished
at that observation; this is prepared orchestration, not new KVM admission.
Its subsequent retained U-state observation records the candidate's removal
after a wrong-null admission, with unchanged kernel HEAD. The comparison stays
conditional; a clean checkout did not mean the rule had landed.

[AGENTS.md](../../AGENTS.md) requires actual identities; [design P4 and KOperations](../../docs/design.md) require the emitted operation’s semantics to match its proof.

The reports excluded the +1 raw admission from source/compiler/composition gains and required fresh compilation with the executed image's descriptors before composition. [Design KOperations and Compilation](../../docs/design.md) owns operation semantics, while [AGENTS.md](../../AGENTS.md) owns honest identities and failures. This addresses the observed wrong binding without adding a redundant product gate. [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md).

## Notice it early

On an image change, inspect every actual KOperation descriptor and ABI before reusing objects. Keep raw loader admission distinct from validated source meaning.

Check predictions about preserved IDs against the rebuilt image's actual function records, even for a constant-only source change. Retain the old prediction and its observed correction as separate evidence rather than letting both describe the final build. This is an existing compilation-binding obligation, not a new runtime provenance gate. [October 1 counterexample](https://github.com/eunomia-bpf/ebpfos/blob/522f851966ca46d9b6a07700bf7c7c534a1cceb1/docs/implementation.md).

Compare the operation name/prototype behind the actual encoded number on both images, including the final instrumented runtime. Keep zero-instruction metadata failures and same-count outcome exchanges visible before describing permission or semantic progress. [whole initial ID-drift report at b719644d](https://github.com/eunomia-bpf/ebpfos/blob/b719644db6bb15959f9c35daadc353720899a771/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole a306 update at fb16b8db](https://github.com/eunomia-bpf/ebpfos/blob/fb16b8db9b850bcd6164b7b70350175e08f45bbf/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md), [whole c775 update at 3ad1d21c](https://github.com/eunomia-bpf/ebpfos/blob/3ad1d21cb26ab1eeac3e454e7db54c753944e885/experiments/m2-busybox-set/KOPERATION-ID-DRIFT.md).

## Related lessons

[changed vmlinux](changed-vmlinux.md), [measurement identity drift](measurement-identity-drift.md), [machine flags and atomicity](machine-flags-and-atomicity.md).

The [October 2 function-metadata retry](../history/data/p-funcinfo-current-20261002.tar.gz.md) preserves another pair of distinct failures. The saved old object stops at an unregistered compiler-barrier identifier before instruction analysis; rebuilding with the archived newer image's identifier reaches the synthetic entry's scalar-pointer refusal. The saved disassembly comparison reports equal instructions after identifier mapping, while the object hashes differ. Its supplemental CSV names the image-local operation/FUNC-ID pairs from the historical writer and preserves both failures. Reaching the later refusal removes the earlier metadata error for this object but isolates no particular intervening kernel change; neither attempt admits or executes the program. The proof-expansion and arena route remain historical, with no current admission gain inferred.

## Global-VAR metadata recurrence, 2026-10-13

The [scalar extern readback/CSV](../../experiments/p-asm-files/native-global-reads-20261013.md)
renumbers BTF while retaining the native list. Three saved objects reject old
IDs 31924 / 32019 / 32045 as non-functions before instruction checks. Recompiling
only the actual three unlowered units with the existing image binder and actual
new BTF resolves the real operations; all three then reach distinct U/V failures.
Both preparation failures and the final paired loads remain compressed under
`results/p-native-global-reads-20261013/`. There is no new identity gate, opcode
lifting, admission or execution claim.

## RT atomic descriptor binding, October14

[The file-lifetime group and CSVs](../archive/experiments/rt-component-runtime/fileref-group-analysis.md)
recurs when a runner passes canonical BTF to the existing operation binder but
boots the strict L1 image. Its existing atomic64 operation is33059 in canonical
BTF and31667 in the execution image;33059 there names a declaration tag. The
first guest refuses at zero processed instructions and executes no component
request. Supplying the actual execution-image BTF and recompiling from source
repairs the binding; no bytecode patch, new operation or verifier change is made.
Both final guests match144 requests/432 direct calls/eight held-call switches,
with full owned-state reconstruction. The three-row readback and rejected
object/log remain compressed. Source layout BTF and execution descriptor BTF
have different roles even when the underlying C records agree.

## Prepared IR already contains encoded IDs, October15

The [indexed writer comparison/CSVs](../../experiments/v-verifier/INDEXED-NOMINAL-WRITERS-20261015.md) first reused WK prepared IR with U's storage image. Even after binding/lowering ran again, inherited BPF assembly retained old numeric IDs; account_user_time stopped at unregistered33148. Fresh extraction of only the71 selected canonical functions and binding against the actual image restores the intended operations and four retained admissions. Saved132-load guest1 is diagnostic; final126-load guest3 supplies the landed candidate's comparison. Neither bytecode patching nor a new identity gate repairs a source-stage mismatch.

The [scheduler BTF finalization check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-BTF-FINALIZE-20261015.md)
first mutates libbpf BTF while retaining its old name-to-ID index. All 13 queried
pairs appear to refuse because old FUNC numbers now select unrelated types.
Rebuilding the view after finalization gives 13 matches and 1,939 correct
incompatible refusals. The product finalizes before `resolve_btfids`, not in a
live indexed view. Both diagnostic outputs remain compressed under
`results/sc-dispatch-btf-dedup-20261015/`; no stale-ID result receives gain credit.

The [whole scheduler image relink/CSVs](../../experiments/rt-live/reemit-analysis.md)
resolves the next form of the same stale-image problem. Retained typed IR has
already erased per-CPU symbol references into coordinates. The rebuilt native
area shrinks by 64 bytes, while individual allocations shift by −3,880, −704,
−64, zero and +3,712 bytes. Re-running ordinary global binding or changing only
instruction IDs cannot repair those addresses. The C++ pre-emission image
linker recovers each original member name and relative displacement from source
BTF, requires equal member storage/contracts in the target, and relocates code
and exact source-write declarations together. All 135 scheduler originals now
load as one object in KVM; 28 host controls include unknown arithmetic/escape
and partial-output refusals. This is complete admission, with zero active
entries and no source differential or per-call timing yet.

The [October16 scheduler finalization comparison/CSVs](../archive/experiments/u-imports/scheduler-btf-finalization-20261016/analysis.md) again finds encoded old IDs inside prepared inputs after ordinary rebinding. The extractor omitted their named instruction-binding table; restore that table against the source image before the existing image linker relocates code and exact source declarations. Eight stale-image loads are diagnostics, not admission gains. An exactly equal complete CPU storage graph can preserve unclassified dynamic expressions and derived template operands while changing IDs; changed layouts and callback contracts still refuse. All88 final relocated member inputs are byte-identical after the stricter callback-contract check. The remaining dynamic index still rejects as unbounded; successful relocation is not a bounds proof.

The [complete October16 scheduler writer class/CSVs](../archive/experiments/u-imports/scheduler-writer-class-20261016/analysis.md) exposes a distinct descriptor coordinate domain: a pointer loaded from a native per-CPU-qualified field carries an object-relative displacement, not an aggregate CPU-area offset. Require a unique allocated source/target VAR, complete equal graphs/qualifiers/tags/callback contracts, the actual per-CPU pointer cell and a bounded original pointee span before retaining that offset and rebinding its instruction ID. Seventeen host controls preserve unknown-origin, selected-instance, changed-contract and overrun refusals. This clears one source migration refusal; cpu_idle_poll still lacks its independent native trace binding and gains no admission. All61 complete baseline write sets are preserved by the C++ relocator, including anonymous type215; removing one rq permission still rejects the store. The full58-function class advances43/admitted7/lost0 on its own matching images, with no source execution or timing claim.

The [WK finalized7,321-ID image/CSV](../history/wk-runs/wk-btf-finalized-cpu-image-20261016T0307Z/analysis.md) finds two rq and two task_struct records in the active per-CPU image even after the resolver finalizer has landed. Retained-BTF mode deliberately preserves existing IDs; a compiler-only replay does not acquire the independently finalized image used by U. A fresh normal relink finalizes before resolving IDs, preserves all24,617 native graphs/tags/parameter names, and boots with7,321 registrations and matching guest BTF. Nominal IDs collapse to one per type; per-function admission still needs the actual rerun. Configuration inheritance and the actual historical2,048 cap remain explicit.

The [three-target application study](../experiments/eval/application-evolution/analysis.md) repeats the pre-body failure on October17:mmap and set_dumpable artifacts from their source images encode KOperation41264,which the unchanged task-view image does not register. Both actual initial loads refuse before instruction0;the pipe body independently admits but its non-syscall task publication refuses ENOENT. Use the already-existing image linker and equal-storage field relocator before both baseline and revised ELF emission. The mmap rebind changes one descriptor/58 instruction uses with0 GEP changes;the exec authority row moves64038→64247 without changing its offset1136/size8. Fresh mmap original/revised task loads then admit and application checks run;this is image binding recovery,not a new pointer hint or verifier relaxation. Original failed objects/logs and both source/target image paths remain in the compressed study replay;no image is copied.


The [October18 missing-binding class/CSVs](../experiments/p-asm-files/live-prototype-bulk-20261018/analysis.md) finds the same retained-use case when the entire `ebpfos.koperation.bindings` table is absent. The earlier fallback handled only an existing empty table. Resolve an actually used descriptor from the exact source image in both cases,then retain target prototype,payload and encoded-byte checks and record the recovered rows. Of314 affected VFS source units,41 initially refuse;29 recover and12 still lack symbolic per-CPU operands. All74 host relocation controls pass,including ordinary native FUNC and contradictory-row refusals. Relocation supplies no verifier or entry authority.

The [VERIFY3 scalar-global class comparison](../../experiments/u-verifier/x4-global-writes/analysis.md) repeats this for component entry targets on October 29. Retained `target_btf_id` values from the census image named different functions in the rebuilt guest; a global-store test instead reached another function’s context contract. The paired test now uses the existing native-symbol lookup in each guest. The original wrong-target results remain raw diagnostics and contribute no source-function tier or gain. This does not add an identity gate or replay a whole-image census.
