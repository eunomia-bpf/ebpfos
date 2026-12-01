# W: original bulk-write authority across union representations

## Question

Can the shared authority reader recognize complete pointer cells written by an original fixed bulk copy through a union, while retaining every value, lifetime, native-binding and partial-pointer check? This is a supporting mechanism for E6 and the agent self-change story. Source declarations and an advanced rejection are not safely admitted versions or workload improvements.

## Setup

Compiler sources were captured from main 6fb3166a76f29b090d948bedd792231b053b3f73 plus this change. The production diff is seven additions and four deletions: six additions/three deletions in the existing bulk_write_region.h and one clarified comment in field_writes.cpp. The reader retains its scalarStorage route and reuses the existing value-independent completeZeroPointerWords predicate for nonempty unions. Every overlapping pointer cell in every alternative must be complete. The original fixed span and native/BTF binding remain required. No active arm, stored value, trusted pointer, nonnull value, lifetime or all-writer fact follows. No BPF emission, ordinary runtime instruction, budget, function exception, unsafe fixture or new unit registration is added.

The controlled class retains all 4,887 canonical Native49/AOT51 roots, original BPF objects, frames, pools, Native49 image/configuration and the held image-export loader. Before and after file mappings differ only in field-authority.tsv. Both arms execute all 4,887 load attempts afresh; there are no verdict-cache hits. Counts use unique canonical loads.csv.gz roots, not manifests containing helpers. Actual verifier instruction limit is 32,000,000, held unchanged. This is a cohort replay, not a six-number whole-image measurement.

E6 separately uses the captured compiler and effects tools on the matched Native48 image, BTF, native object and build/source context in validator-current. All 97 original Native bodies compile; their original lowerings supplement the originals, giving 194 authority inputs. Neither candidate supplies its own original authority. All 206 retained C versions are freshly attempted; 21 stop at frontend/extraction, 185 selected roots compile into 183 objects and two arena_alloc_pages versions stop at the same compiler signedness assertion. Each arm loads the same 183 candidate packages against its authority table. Two existing positive loader controls are outside the 103-pair denominator. Four existing upstream negatives are loaded but never executed or published.

Raw output is results/uc2/w-copy-05/ and results/uc2/w-copy-05-e6/. Existing tools supply the path: run.py --run w-copy-05-e6 --real-fixes --source-c --source-constants --image-inputs /workspaces/uc2-inputs/w-copy-05/context --compiler /var/tmp/uc2-w-copy/profile; class admission uses tools.aot.census_export with recorded commands. Small control scripts are archived before launch to survive container loss. The private SDK KVM memory minimum is 12GiB for the maintainer resource rule; this changes scheduling only. Heavy class and E6 work is serialized. No tools.eval measure runs.

## Results

| Population or metric | Before | After | Newly verified | Lost |
| --- | ---: | ---: | ---: | ---: |
| Class verified /4,887 | 14 | 14 | 0 | 0 |
| Class missing-field-authority refusals | 1 | 0 | - | - |
| Class remaining memory-write-authority refusals | 5 | 5 | - | - |
| E6 post-fix verifier plus forward effects /103 | 1 | 1 | 0 | 0 |
| E6 field-authority refusals /206 versions | 1 | 1 | - | - |
| Established defect-caused pre-fix verifier refusals /103 | 0 | 0 | - | - |

Only vfs_open changes normalized class rejection: missing authority at type 43150, offset 64, size 8 becomes stored value is untrusted or expired. Both bodies remain refused. The 14 verified names are identical. Its original 16-byte memcpy into an anonymous file union now yields exactly two 8-byte declarations at offsets 64 and 72. Six real-BTF partial-width queries at those cells remain refused; the two full-width queries become allowed. All 37 existing host image controls pass with their actual main invoked; these are host checks, not KVM execution claims.

Native49 declarations grow 1,884,496 to 1,886,855: 2,359 added rows across 73 functions, none removed. Native48 E6 declarations grow 4,468 to 4,484: 16 added rows only for check_mem_reg, whose candidate C versions stop before verification. Existing lowered originals already supply the other relevant copy authorities. These are source rows and width partitions, not verified-function gains. Remaining memory-write-authority roots include queue_wc_store, cmdline_proc_show, __seq_puts, vmstat_show and seq_buf_puts. This does not establish that the entire W family is complete.

E6 outcomes and normalized first diagnostics are identical in both arms. Post-fix: 1 verified, 86 actual verifier refusals, 5 loader faults without verifier logs, 10 frontend/extraction stops and 1 codegen stop. Pre-fix: 1 verified, 85 verifier refusals, 5 loader faults, 11 frontend/extraction stops and 1 codegen stop. The loader failures are unresolved native externals, not verifier bug detections. Both arms have the same following post-fix results by bug kind; the CSV records each arm explicitly.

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

Only pair 87, ring_buffer_iter_dropped (logic_or_policy), verifies on both versions. The old body resets missed_events and the fix removes that write. Forward old-to-fixed effects allows the fix; reverse fixed-to-old refuses affected_effects_differ with detail affected_effect_not_covered. This is fix-relative regression detection, not a verifier diagnosis of the original bug. The original logic error remains admitted.

No pre-fix verifier refusal is established as defect-caused. Equal barriers on both versions, changed registers/instruction numbers, or unequal first barriers alone receive no causal credit. Source review confirms that pair 28's false-positive regex logic remains loop-rejected on both sides; pair 51's truncation fix remains object-bounds/representation-rejected on both. Pair 10's fixed ftrace_find_rec_direct adds a preemption-counter write outside its read-only original body; it correctly remains refused. No authority is borrowed from another function. Per-version CSV rows retain diagnostics and attribution notes.

## Admission boundary and setup correction

The matched Native49 vfs preflight reaches the actual verifier in both arms and preserves the untrusted/expired-value refusal after field authority is supplied. The four retained upstream-negative packages instead return loader EINVAL on Native49 without verifier logs. Those attempts supply no safety evidence. The already validated vfs comparison is retained; only supplemental negatives move to their established Native48 image/loader path. Final E6 repeats them on Native48 using its new authority table.

On Native48 all four reach the verifier and remain refused: R15 is invalid, R2 is unreadable, R0 is unreadable, and an 8-byte stack write at R10+8 is invalid. The negative-results CSV gives actual receipts. These outcomes establish no corresponding negative result on Native49. Failed setup and deferred-controller statuses are preserved; no negative body, permission or admission oracle was changed. All valid class and E6 comparisons retain matched images and inputs. The independent plan reviewer accepted this correction.

## Limits and conclusion

Admission catches modeled bugs, not malice. Logic errors remain admitted, and locking or lifetime errors outside the verifier model can remain admitted. This repair proves only original destination coverage for complete cells; it does not prove active union phase, value trust, ownership, lifetime, enclosing-object capability, Native effects or semantic correctness. Read-only and partial-pointer checks remain. The unchanged untrusted-value refusal is observed evidence that destination permission supplies no pointer capability.

Results use current-main compiler sources captured at the stated revision with fixed Native48/49 contexts. They do not establish current-main kernel/verifier composition, a whole-image verified share, performance improvement or peer isolation. No plan target first verifies: the latest E9 eligibility receipt has 0/25 verified targets, so E7 has not started. No model was asked to generate harmful code, and no unsafe test code was authored. E6's bug-discrimination pass criterion is still unmet. The measured W missing-field refusal falls 1 to 0 while admission stays flat; the remaining write-scope and value/protocol barriers need their own generic proofs.

## Cleanup

Reclaimed **10,286,182,400 allocated bytes** this step: **7,077,892,096** from superseded Workspace builds and guest staging, and **3,208,290,304** from the finished private node scratch. Receipts are cleanup-first.json, cleanup-old-guests.json, cleanup-old-replays.json and cleanup-final.json in the raw directory. Prior-step cleanup is excluded.

Live process references, protected original/context/image paths and current retained-input links were checked. C/IR/frontend sources, extracted roots, current inputs and raw admission evidence remain. No other workstream's scratch or shared source cache was removed. The final private scratch occupied 3,208,290,304 allocated bytes, below 15GB, and is now absent.

Retained UC2 inputs have a conservative **18,605,244,416-byte upper bound**: the prior conservative bound plus both entire current input directories, without subtracting this step's Workspace deletions. This remains below 20GB. All scientific jobs have completed.
