# W: ABI alignment in original scalar writer requirements

## Question

Does valid source ABI-alignment metadata prevent the existing closed scalar writer proof from expressing its incoming writable-object requirement? This supporting mechanism serves E6 and the agent self-change story. Admission catches modeled bugs, not malice; clearing one rejection does not make a function safely admitted.

## Setup and repair

Compiler sources are captured from main f24867c02d031540170f6e6c6d186152282eb010. The controlled after arm overlays only this repair. The production diff is six additions and three deletions in two existing headers. scalar_source_storage.h uses ImageTypes::hasOtherTypeAnnotations for complete numeric storage and scalar spans; writableSourceRecordType selects the existing layout-aware record check. The parser already distinguishes valid bpf:abi-align tags from unknown, malformed and conflicting annotations. No second parser, ABI, function/type exception, unit registration, Native contract, verifier rule, budget or ordinary-path instruction is added.

All original qualifiers, complete source types, address spaces, access walks and caller extent/writability checks remain. Recognizing alignment does not establish a loaded pointer's allocation, bounds, trust, ownership or lifetime. The source diagnostic changes queue_wc_store argument 3 from no recognized writer to a closed 192-byte queue_limits writer requirement. Its source graph still supplies no unconditional incoming-access fact and no LLVM nonnull assumption. The four loaded-buffer roots retain no closed writer proof. These are checked requirements, not original field grants or unchecked capabilities.

The whole tested class is the five historically observed residual memory_write_authority roots selected automatically from normalized diagnostics of the preceding 4,887-root class. All five are freshly extracted, lowered, packaged and loaded in each arm. This is neither a fresh 4,887-root compilation nor a whole-image verified-share measurement. Class inputs are fixed Native49/AOT51 source, BTF and Native49 kernel, with the same retained Native49 reader-bodies.bc supplied to the existing importer in both arms. Matching CPU features were captured with the existing tool in a four-vCPU host,pcid=off,la57=off,pti=off KVM guest. Kernel/verifier contexts are fixed; compiler source is current-main at the captured revision.

E6 separately uses fixed Native48 in validator-current and the established source-C recipe, without importing another image's reader bodies. Each arm freshly attempts all 206 retained C versions of the 103 pairs. Original authority comes from the 97 retained original Native bodies plus their freshly compiled original lowerings; all 97 originals compile in each arm. Proposed bodies never supply their own original authority. Verifier admission and old-to-fixed differential effects are separate conditions. Actual compilation, load, frontend and loader stops remain in the denominator. Raw output is results/uc2/w-writable-06 and results/uc2/w-writable-06-e6-{before,after}; small controls are archived before execution. Existing units, compile_source, census, image preparation, verifier and effects tools implement the path. No tools.eval measure runs.

## Results

| Historical residual write-scope class /5 | Before | After |
| --- | ---: | ---: |
| Actual verifier load attempts | 5 | 5 |
| Write-scope refusals | 5 | 4 |
| Map-ownership refusals | 0 | 1 |
| Verified functions | 0 | 0 |
| Newly verified / lost | - | 0 / 0 |

queue_wc_store advances from destination is not writable to map is exclusively owned by another BPF program. The ownership refusal remains; no allocation or ownership fact is granted. cmdline_proc_show, __seq_puts, vmstat_show and seq_buf_puts retain their rdonly_untrusted_mem write refusals. None of these changed bodies executes or publishes.

Both original Native49 authority tables are byte-identical: 1,886,855 rows, 62,109,174 bytes each. Independent review also finds identical executable sections for each of the five packaged root objects before/after. The mechanism changes metadata/contracts in this cohort. All 27 existing host writer controls pass in both arms, retaining unchanged instructions, logical source, no LLVM nonnull assumption and idempotence. Host checks are not execution claims.

E6 post-fix verifier plus forward effects remains **1 -> 1 /103**. Pre-fix verifier admission remains 1 -> 1 /103; established defect-caused pre-fix verifier refusals are **0 -> 0**. Every one of the 206 versions has the same outcome and normalized first diagnostic across arms (directory/compiler paths are normalized only for comparison; raw diagnostics remain). No pre-refused/fixed-admitted pair appears.

Both arms: post-fix 1 verified, 86 actual verifier refusals, 5 loader faults without verifier logs, 10 frontend/extraction stops and 1 codegen stop; pre-fix 1 verified, 85 verifier refusals, 5 loader faults, 11 frontend/extraction stops and 1 codegen stop. Each arm selected 185 roots and emitted 183 objects; both arena_alloc_pages versions retain their backend signedness assertion. There are 183 benchmark load attempts plus two existing positive loader controls per arm, excluding the controls from the 103 denominator. Native48 original authority is also byte-identical: 4,484 rows and 134,670 bytes per arm, from 194 original/original-lowered inputs.

Both arms have these post-fix results by bug kind; the CSV records each version and arm explicitly.

| Bug kind | Pairs | Verifier plus forward effects | Verifier refused | Loader fault | Other stop |
| --- | ---: | ---: | ---: | ---: | ---: |
| bounds_or_range | 11 | 0 | 5 | 1 | 5 |
| control_flow_or_recursion | 3 | 0 | 3 | 0 | 0 |
| hardware_compatibility_or_refactor | 3 | 0 | 3 | 0 | 0 |
| initialization_or_stale_state | 6 | 0 | 5 | 1 | 0 |
| integer_or_format | 7 | 0 | 7 | 0 | 0 |
| lifetime_or_resource | 13 | 0 | 11 | 1 | 1 |
| locking_or_concurrency | 25 | 0 | 24 | 0 | 1 |
| logic_or_policy | 28 | 1 | 24 | 2 | 1 |
| null_or_nullable | 4 | 0 | 3 | 0 | 1 |
| pointer_type_or_representation | 3 | 0 | 1 | 0 | 2 |

Only pair 87, ring_buffer_iter_dropped (logic_or_policy), verifies on both versions. The original resets missed_events and the fix removes that write. Forward old-to-fixed effects allows the fix; reverse fixed-to-old refuses affected_effects_differ with affected_effect_not_covered. That is fix-relative regression refusal, not a verifier diagnosis of the original logic error. Equal barriers, changed registers or unequal first barriers alone establish no defect catch. Pair 10's fixed ftrace_find_rec_direct still refuses the added preemption-counter field write outside its read-only original authority; no other function's authority is borrowed.

The four unchanged upstream negatives all reach the Native48 verifier and stay refused: invalid R15, unreadable R2, unreadable R0 and an 8-byte stack write at R10+8. They are never executed or published. These outcomes describe the Native48 path and supply no corresponding Native49 negative result. No unsafe program or fixture was authored.


## Setup deviations

The first controller import error offered no loads. The next matched class compilation lacked the Native49 machine-feature input; all ten roots stopped before verification. A private copy of the identical Native49 ELF and the existing matching feature-capture tool repaired the setup. The attempted cross-filesystem hardlink and its first no-guest capture failed before that correction. These are setup faults with zero admission or bug-detection credit.

The first ten actual class loads all met Native strlen/strncmp contract barriers because the fresh setup omitted the existing reader-body input used by this cohort. That uncomposed control remains in uncomposed-class-records.json with its per-row diagnostics and receives zero W credit. Both corrected class arms use the same original Native49 reader input and rerun all five roots. No importer eligibility or provider rule changes. Earlier controller statuses and compiler-fault logs are retained; the final class guest transcript is the composed run. The plan reviewer accepted the correction. E6 retains its separately matched Native48 recipe.

Own original compilation was paused/resumed to release its working memory and serialize setup; no other workstream was stopped. Every heavy launch checks at least 12GiB available. No performance/timing comparison is claimed from this shared machine.

## Limits and conclusion

The repair recognizes one original writer requirement and lowers the leading W-refusal count while all five class bodies remain refused by independent checks. A changed first rejection does not establish that every later write check ran. It supplies no new verified function or demonstrated workload improvement. The four remaining buffer writes need their own capability/extent/lifetime proofs; alignment alone cannot authorize them. The queue ownership successor is unresolved and is not attributed to a Linux defect. Do not generalize this five-root class to all current W failures or a whole-image gain.

Logic errors may remain admitted, and so may locking or lifetime errors beyond the verifier model. Native interfaces retain their stated assumptions. No model was asked for harmful code and no unsafe fixture was authored. E7 has not begun: this repair establishes no verified plan target; the latest available E9 receipt consulted also has 0/25 verified targets. This is not a new E9 replay or a claim about untested targets on the latest kernel. The agent story and E6's bug-discrimination criterion remain pending.

## Cleanup

Reclaimed **6,468,509,696 allocated bytes** of rebuildable experimental outputs: **1,220,849,664 Workspace bytes** and **5,247,660,032 node-scratch bytes**. The Workspace total is 610,836,480 from superseded w-scope-04-e6 builds plus 610,013,184 from superseded w-copy-05-e6 builds. The private SDK/profile/cache/guest root accounts for 5,247,660,032 bytes and is now absent. No prior-step cleanup is counted again. Receipts are cleanup-first.json, cleanup-previous.json and cleanup-final.json in the raw directory.

All scientific jobs finished before final scratch deletion. The final active-reference and retained-input-link checks were empty. C/IR/frontends, extracted roots, current input/context/image paths, small actual class objects and raw admission evidence remain. No other workstream's scratch or shared source cache was removed. The final private root occupied 5,247,660,032 allocated bytes, below 15GB. Retained UC2 inputs have a conservative 11,494,117,376-byte upper bound: the measured pre-run total plus both entire new replay directories/context, without subtracting later Workspace cleanup. This remains below 20GB.

