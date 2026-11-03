# CODEGEN ABI preflight result review

Reviewed 2026-11-03 by the independent codegen_abi_result_review agent. This is a focused dependency review, not the final whole-image performance review. No kernel builds or implementation edits were performed by the reviewer.

The full ABI preflight is not complete. Its before control stops at module initialization, before any BPF ABI program executes. The actual statuses are module.rc=22 and driver rc=3; the module registration set contains a zero unresolved BTF ID for compiled_packed_input_stack. Keep this failure distinct from both compiler contract checks and JIT execution results. It is not evidence of a JIT frame regression or a verifier refusal.

## Evidence

| Observation | Result | Evidence |
| --- | --- | --- |
| Scalar source contract, standard C | emitted alignment16 | /workspaces/uc1-inputs/codegen/alignment-contract/results.json |
| Scalar source contract, kernel override | emitted alignment8 | same record |
| Explicit function stack requirement32 | emitted alignment32 | function-debug.ll/bc/o in that directory |
| Native-sequence before/after controls | module, execution, intended missing-frame rejection and guest launch all rc0; every compare line matches | results/uc1-codegen/native-sequence-config-{before,after}/run |
| Native-sequence module unload | unsupported: rc1 with ENOSYS; MODULE_UNLOAD=n | same raw output and explicit unload-unsupported.txt |
| Complete ABI before control | module initialization EINVAL, no ABI execution | results/uc1-codegen/abi-control-before/native_abi/native-entry-stack |

The module ELF contains compiled_packed_input_stack and its DWARF original C subprogram with all nine parameters. Its final BTF lacks both the FUNC and its name. Read-only detached Pahole encoding of the actual module using the saved BEFORE vmlinux prints the uncertain-parameter-location diagnostic for precisely that function. The storage-normalization pass removes stale VARs and their tags, not this function; the nearby storage warning is not its cause.

This follows Pahole's packed stack-parameter heuristic: its source checks aggregate parameters after the register-parameter range and labels their location uncertain. The consistent-function setting then omits the function. See the [upstream BTF encoder source](https://kernel.googlesource.com/pub/scm/devel/pahole/pahole/+/fe6738f4b46b63dcdc5b15b252a014b3eaba16a4/btf_encoder.c). This is not corrected by swapping current and pinned fixture sources: the native module source is identical at the pinned compiler revision and current checkout.

A small native C diagnostic was compiled and encoded entirely through memfd objects, with no fixture edit. Clang18, kernel alignment8, and Pahole1.31 reproduce the omission for a nine-argument function with the same packed by-value parameter. Consuming every argument in volatile private storage, O0, optnone, or frame pointers still produces the omission. Therefore a placeholder body-use correction is unsupported and should not be applied.

With only consistent_func omitted from the explicit feature list, the same unchanged diagnostic emits the FUNC and the exact prototype: seven word parameters, the original packed record by value, then the last word. Pahole misleadingly still logs a skipping message in this mode, so inspect the actual BTF rather than treating that text as a verdict. This diagnostic establishes an input-preparation route; it does not certify the complete fixture, whose two-arm module load and all existing execution/tier oracles must still pass.

## Required correction and limits

For the controlled native ABI fixture only, derive the actual Kbuild PAHOLE_FLAGS using the same module build options and remove only consistent_func from its comma-delimited feature argument. Pass the resulting PAHOLE_FLAGS as one make command-line variable in the existing test module builder. Do not copy the default catalog, add a test node or wrapper, remove a function/BTF ID, change C signatures or result expectations, or alter the production kernel BTF defaults. The normal discovered flags are -j (or -j2 with the existing builder's parallel setting), features encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs, plus attributes,layout,global_var and lang_exclude=rust.

The actual Kbuild values can be printed without a persistent file using an --eval target whose recipe prints PAHOLE_FLAGS. The generated output-directory wrapper propagates that target to its recursive make and reports a harmless target-recipe override warning; retain the diagnostic. Apply the single feature omission to all native fixture prototypes, preserving every existing normal-load, entry/caller/callx-tier, output, context and control assertion. Record this test-local BTF-generation deviation separately from product timing configuration. It does not establish verified native machine code or remove the production producer limitation.

Do not remove consistent_func globally: it also protects against genuinely inconsistent optimized native prototypes. A production repair would require source-proven native prototype recovery in the existing producer, not a name-based exception.

Static inspection finds no additional defect in the proposed native-frame8 layout: local storage, sequence spills, saved callee registers and outgoing arguments remain disjoint; the incoming frame stays RBP-based; wider requirements retain realignment. The compiler companion is necessary because the old local-only tag underdescribes the supported standard ABI minimum. The native-sequence checks support those bounded mechanisms. They do not replace the pending complete ABI controls, common-input image boots or paired whole-workload timings. The existing profiles identify a removable candidate, not the largest causal slowdown. No performance or specialization verdict is justified yet.

## Process-path attribution follow-up

Read-only review of the retained Native49/AOT51 images and existing application callchains supports frame realignment as a concrete generic cost candidate, but does not establish it as the largest cause. At this review point, results/uc1-codegen/file-profiles is absent and its initial log is empty; the controller only imported image_workloads without invoking run. No file-profile result is asserted here. The corrected profiling run and common-input before/after timings remain pending.

The existing process callchains associate observed page initialization with allocation plus clone/address-space-copy and fault anchors. This locates relevant work but supplies no function latency ratio. The 58-byte clearing primitive and its alternatives are identical, so a slower clearing implementation is unsupported by these records. Samples at IRQ restoration can also reflect deferred interrupts; they do not apportion lock cost.

Complete code ranges were taken from each ELF function's st_value/st_size and disassembled with start/stop addresses. A symbol-only objdump selection can stop at internal AOT symbols and undercount its body. The following are static code-shape diagnostics, not dynamic instruction totals or any image-coverage measure:

| Function | Native/AOT bytes | Native/AOT nonpadding instructions | Native/AOT static call sites | Observation |
| --- | ---: | ---: | ---: | --- |
| kernel_init_pages | 64/169 | 17/31 | 1/1 | same clearing call; forced frame and extra global-address setup |
| vfs_read | 436/711 | 116/183 | 3/3 | call boundary count unchanged; frame and body inflation |
| vfs_write | 689/1042 | 165/249 | 7/7 | same call count, changed ordering; movabs1/5 |
| vfs_fstatat | 123/189 | 44/53 | 5/5 | same named callees; no movabs in either; frame overhead directly visible |
| filename_lookup | 294/907 | 81/155 | 5/8 | expanded zeroing plus duplicated fallback tail |
| copy_mm | 315/440 | 77/97 | 5/4 | AOT no longer calls memcpy; no general added-call explanation |
| copy_process | 3936/4856 | 833/994 | 62/61 | movabs6/31, register/addressing cost also plausible |
| handle_mm_fault | 6816/9238 | 1530/2050 | 104/95 | movabs12/51, larger body; fewer static calls |

Nonpadding excludes nop variants and int3. This exclusion is only a reproducible code-shape count: some nops execute, whereas reserved/dead slots do not. kernel_init_pages has 41 AOT nop/int3 instructions versus2 native; treating all72 decoded AOT instructions or the169/64 byte ratio as executed overhead would be wrong. Static call-site counts likewise are not invocation counts.

The metadata wrapper vfs_fstatat is useful contrary evidence against blanket lost-inlining or global-address explanations: both versions call do_getname, __getname_maybe_null, vfs_fstat, vfs_statx and putname, and neither materializes a global address with movabs. Its native entry saves four used callee registers; the AOT entry additionally establishes its incoming frame, saves R12, aligns RSP, and uses R12 for the private frame. Removing forced realignment is a direct intervention on that extra sequence. Remaining register-save/addressing choices still differ; the patch is not a complete calling-convention repair.

A material competing class appears in filename_lookup: native calls memset for224 zero bytes, while AOT emits28 immediate eight-byte stack stores. Its AOT code also duplicates the path_lookupat/restore fallback tail for filename-null/non-null paths. There are six static path_lookupat sites versus native3, but one control-flow arm executes, so this does not show twice the dynamic lookups. Bulk-memory lowering and missed tail merging can explain much code growth independently of frame alignment. In copy_process and handle_mm_fault, extra movabs/address setup is another concrete candidate.

The selected read/write/stat functions do not gain universal extra call dispatch. Existing source-call structure and fewer static calls in several large functions also fail to support lost inlining as a universal primary cause. Conversely, these observations do not rule out allocation, register pressure, lowered memory intrinsics or addressing costs in particular hot paths. No runtime BPF instruction-limit-check cost is demonstrated; compilation/admission limits and execution cost are different questions.

The causal decision remains the common-input JIT ablation on complete paired workloads. A weak or mixed alignment effect should redirect diagnosis toward the remaining bulk-memory, addressing and code-shape classes; it must not be described as the largest slowdown cause merely because the prologue is visibly removable. Do not convert sample-share differences into percentages of slowdown or pool these historical diagnostic profiles with the new clean timing cohort.
