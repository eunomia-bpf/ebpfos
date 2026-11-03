# UC2: paired admission of existing real Linux fixes

## Question

For the change study's existing 100-fix collection, does normal static admission refuse the pre-fix implementation, admit its matched post-fix implementation, and distinguish the actual defect? Which bug kinds are refused or remain admitted on the UC2 path?

The operator's 2026-11-03 threat model is **bug detection, not protection against malicious authors**. Logic mistakes remain possible after verification, as do locking and lifetime mistakes outside the modeled contracts. No unsafe code was authored, mutated into new variants, requested from a model, published, or invoked for this study. All pre-fix code is existing archived Linux material.

**Preserved-IR baseline result:** all 103 preserved function pairs were attempted, with zero defect-attributed old-refused/new-admitted pairs. Most outcomes expose import, contract and representation limitations that also reject fixed code. The actual pre-fix `ring_buffer_iter_dropped` logic bug passes the normal verifier; the subsequent effects checker refuses both regression and fix directions. This is useful boundary evidence, not a bug-catch rate or successful fix-deployment result.

## Setup

The original study has 100 change rows. Its principal WK raw archives were permanently lost in the prior cleanup, as [the archive record](../../../results-archive/analysis.md) discloses. Its committed post-fix CSV survives, but cannot establish how pre-fix code verifies. We instead recover the existing `frontend/` tree from `results/u-global-declarations-20261024.tar.gz` into `/workspaces/uc2-inputs/real-fixes/source-pairs/`. It retains C sources, configured LLVM IR, actual patches, apply receipts, source-span/footprint metadata and old/new direction for **103 function pairs across 79 fixes**. The remaining **21 original rows stay unavailable** in [fixes.csv](fixes.csv), not excluded as successes or synthesized anew.

The retained inputs are patch-projected configured source snapshots: 22 fixes were forward-applied and 57 reverse-applied. They are not full clean historical parent/fix source trees. Among the 79 fixes, metadata marks 64 source footprints complete and 15 incomplete; nine include selected holder roots outside the directly changed declarations. The source snapshots use the original study's configured context. Both halves now share the same retained compiler and AOTDEMO execution context, which differs from the old study build: cross-configuration storage, layout and native-import mismatches are explicit limitations, not bug catches.

All work runs in the existing `yunwei356/ebpfos-dev` Workspace and shared main checkout through the supplied Windows route, without pi. It reuses the current UC2 `run.py` adapter and existing modules:

1. The shared `units --native-pointer-results --select-function` source splitter receives each existing old/new IR. Every one of the 206 manifests contains exactly its selected root.
2. `tools.componentizer.whole_kernel.compile_source.compile_source` runs the existing per-source lowering pipeline, using `/workspaces/rung1-inputs/compiler-20261031-lazy` and AOTDEMO's native/BTF image. Default compiler concurrency is unchanged. No source screen, checked-mode retry, or new verifier rule is added.
3. The retained AOT `census-unit`, shared `runtime.link.pipeline.emit` and `runtime.link.image.prepare` package every emitted result with `tier=verified`.
4. A real KVM guest runs the existing no-publication `image-export` loader on each independently prepared version. It uses AOTDEMO's already-working per-scope image, Linux 7.1.8+ build #5, four vCPUs, 2048 MiB, and the inherited CPU/kernel options recorded in [config.json](config.json). No trusted fallback is requested.
5. A known normally verified UC2 getuid object is loaded before and after the matrix. Both controls pass. No buggy version is attached, selected, called, or executed by a BPF test-run.
6. For normally admitted pre-fix code, the shared source-effects reader/comparator checks the pre-fix proposal against its post-fix baseline. The reverse direction is measured separately on the same captured source reports to distinguish effects incompatibility from bug/fix discrimination.

The ordinary path, peer isolation and timing experiments remain in the parent UC2 analysis. This continuation measures static admission, not an exploit or a second runtime peer experiment. `tools.eval measure`, whole-image builds, design files, alternate checkouts and runtime policy changes are untouched.

The __sched_fork paired preflight compiled both versions and reached actual normal-verifier refusal on both. The full run then attempted every preserved pair. Raw results are `results/uc2/real-bugs/full-01/`, with actual source/compiler/package inputs under `/workspaces/uc2-inputs/real-bugs/full-01/`; sources remain under `real-fixes/`. Total UC2 inputs occupy about **0.915 GiB**, within the authorized 20 GB. The exact restore and run commands are in config.json.

## Results

### Outcomes and denominators

| Stage or result | Versions |
|---|---:|
| Existing source versions attempted | 206 |
| Compiler/backend stop | 2 |
| Actual packaged exporter attempts | 204 |
| libbpf binding stop before normal verifier | 33 |
| Normal-verifier refusal after zero processed instructions | 149 |
| Normal-verifier refusal during instruction verification | 20 |
| Normal verifier and JIT export admitted | 2 |

The two compiler stops are the old/new `arena_alloc_pages` pair, both reporting a surviving `__compiletime_assert` signedness error. This is not attributed to the node-ID validation defect fixed by its patch. Binding failures name unresolved original symbols such as `.str`, `.str.41`, `__ebpfos_native_address` and `filesystems_freeze_ptr`; they are not verifier rejections.

| Paired outcome | Function pairs |
|---|---:|
| Both halves refused by normal verifier | 84 |
| Both halves admitted normally | 1 |
| Old reaches verifier; new stops at binding | 1 |
| Both stop at binding | 16 |
| Both stop in compiler/backend | 1 |
| Old refused by verifier; new admitted | **0** |

Of the 84 both-refused pairs, 74 stop at zero-instruction checks on both sides and ten reach instruction verification on both. One side of the `futex_hash_allocate` pair reaches a zero-instruction verifier refusal while the other stops at binding. No defect-selective catch follows from that asymmetry.

| Reachability scope | Pairs | Distinct fixes |
|---|---:|---:|
| At least one half reaches normal verifier | 86 | 65 |
| Both halves reach normal verifier | 85 | 64 |
| Both halves reach instruction verification or admit | 11 | 9 |
| Every selected root reaches normal verifier on both halves | ? | 62 |
| Above, also metadata-complete footprint | ? | 50 |
| Complete fix admitted on both halves | **0** | **0** |

?Reaches verifier? includes real kernel BPF-load prechecks that process zero instructions. It must not be read as analyzing the defective instruction. The only admitted root belongs to a multi-function fix whose other two selected roots refuse, and metadata marks its full footprint incomplete. A single admitted root cannot establish whole-fix or whole-path admission.

Twenty of the 102 emitted pairs have equal allocatable section payloads and symbol-normalized relocations. This structural equality is not a semantic-equivalence proof, but it prevents treating those entries as differentiated tests of the source defect. [pairs.csv](pairs.csv) preserves equality, holder/direct-change status, reachability, final diagnostics, effects and all outcomes.

### Refusal mechanisms versus actual bug kinds

| Actual terminal refusal class | Versions | What it establishes here |
|---|---:|---|
| Source BTF native extern requires trusted tier | 147 | Current native-import/tier obligation; both fixed and buggy code can stop before instruction analysis |
| Native sequence requires privileged trusted tier | 2 | x86 sequence is outside normal verified emission; neither version is counted safe |
| Native call lacks complete memory contract | 11 | Unsupported call contract, not the caller's original bug |
| Arithmetic on nullable pointer | 4 | Actual typed-pointer check; the matched fixed versions also refuse |
| Typed memory range access | 2 | Actual range check in both versions; not the temporary-string truncation defect fixed by this patch |
| Missing field-write authority | 2 | Actual write-authority check in both versions, not the module-reference timing bug |
| Scalar memory access | 1 | Actual pointer-model refusal in fixed code; not evidence that the old reference-count bug was caught |

Terminal diagnostics are taken immediately before the verifier's processed-instruction statistics. Earlier warning chatter about missing native contracts is not substituted for a later actual failure. For example, `cppc_set_perf` ultimately refuses nullable per-CPU pointer arithmetic; `trace_probe_match_command_args` refuses range accesses in both halves; `event_enable_trigger_free` refuses missing field authority in both halves.

Classifications are coarse primary bug/change kinds, grounded in the retained message and patch when available; the missing 21 rows have subject-only classifications. Some original rows are hardware compatibility, mitigation, feature or refactoring changes. This collection is not 100 homogeneous memory-safety bugs. SysRq dispatch is classified as logic even though its repair changes an unlock helper. The classifications and availability are in [fixes.csv](fixes.csv); aggregate strata are in [bug-kinds.csv](bug-kinds.csv).

| Primary bug/change kind | Preserved fixes | Function pairs | Both reach verifier | Both reach instruction verification/admit | Both normally admitted |
|---|---:|---:|---:|---:|---:|
| Bounds/range | 9 | 11 | 7 | 1 | 0 |
| Lifetime/resource | 9 | 13 | 12 | 3 | 0 |
| Locking/concurrency | 16 | 25 | 22 | 0 | 0 |
| Initialization/stale state | 5 | 6 | 5 | 0 | 0 |
| Null/nullable | 4 | 4 | 4 | 0 | 0 |
| Integer/format | 7 | 7 | 5 | 1 | 0 |
| Pointer type/representation | 2 | 3 | 3 | 0 | 0 |
| Logic/policy | 23 | 28 | 21 | 4 | 1 |
| Control flow/recursion | 1 | 3 | 3 | 1 | 0 |
| Hardware compatibility/refactor | 3 | 3 | 3 | 1 | 0 |

There is **no defect-attributed verifier catch in any stratum**. This does not establish that every such bug passes verification. Most could not reach the relevant modeled operation under this source/import context. In particular, all locking/concurrency pairs stop before instruction analysis; claiming they were detected as locking errors would be false. The prior UC2 wrong-return and credential-change controls already show admitted logic mistakes. This matrix does not establish admitted real locking/lifetime defects, nor a guarantee that the verifier would catch them once their generic contract barriers were removed.

### The normally admitted real logic bug

Commit `fbbc72db89a5da91ab7872082e05f96be0ecc5d4`, ?ring-buffer: Fix reporting of missed events in iterator?, changes three selected roots. In its preserved old source, `ring_buffer_iter_dropped` reads whether `missed_events` is nonzero, clears that field, and returns the old observation. The fixed source only reads; clearing moves into the appropriate reset/advance operations. Thus a query in the old implementation can consume the pending indication at the wrong point. Both bodies are present and their emitted allocatable payload/relocations differ; this is not an optimizer-erased source-only difference.

Both versions pass normal verification and JIT export in the same guest. Ordinary verification accepts the old bug because a permitted, typed counter write and boolean return do not prove the intended iterator protocol. The recorded load receipts are explicitly `verified`, load_error=0 and verified_error=0. This is root admission only: the old code was never invoked, the related roots do not all admit, and no functional bug-triggering runtime claim is made.

The source-effects comparison, post-fix baseline to pre-fix proposal, is checkable but refuses with `affected_effects_differ` and `affected_effect_not_covered` for candidate effects. That is a real refusal on the complete UC2 admission sequence. However, reversing the comparison also refuses, so it does **not** selectively recognize the regression or establish successful admission of the real fix. It establishes an incompatible update footprint under the current comparator. We do not count it as semantic bug detection.

### Completed execution checks

The full guest has all 204 expected per-version export receipts, the end marker and launch return 0. Both surrounding known-verified controls succeed. Its kernel log contains no BUG, Oops, WARNING or panic. The independent read-only reviewer reproduces the counts, source direction, equality cohort, terminal diagnostics and effects symmetry. [result-review.md](result-review.md) records its five separate judgments and the classification correction. No background UC2 compilation or guest is left running.

## Limits and conclusion

Normal admission refuses the tested representation/contract violations, but most matched fixed versions are refused too. The observed refusals cannot be promoted to a defect-detection rate. The one normally admitted preserved logic bug is then blocked by a nonselective effects incompatibility; zero whole fixes or buggy versions are deployed or executed in this continuation.

The source set is a preserved configured, patch-projected subset rather than all historical code and configurations. Missing snapshots, incomplete footprints, unchanged emitted bodies, generic native-call contracts, cross-configuration bindings, and closure obligations all restrict interpretation. Verification of a root does not establish its complete reachable path, its semantic protocol, all shared-state invariants, or correct locking/lifetime behavior outside the model. These results make no malicious-author protection claim.

The bounded UC2 compile?normal verify/JIT?effects?scope?rollback mechanism remains demonstrated by the parent experiment. Five useful process improvements remain unestablished by its timing results. This real-fix continuation supplies an honest limit: the current path admits an actual logic bug at normal verification and largely refuses both sides of other real changes for broader representation reasons. The next useful work is to make existing generic native-import memory/context contracts checkable and then revisit defect-specific pairs under matching source/image contexts; adding bug-specific screens, weakening normal verification, or counting generic failures as bug catches is unsupported.


## Real-change admission repairs, 2026-11-03

The operator redirected UC2 to real-kernel change admission, stopped additional constant-return demonstrations, and changed the commit prefix to ADMIT. All 103 pairs remain the denominator. Earlier records above describe the preserved-IR run, not this source-context control or repair.

### Setup and source-context control

The unchanged retained C snapshots were recompiled through matching AOT Kbuild recipes, current configured headers, source paths retained with Clang VFS, and the existing declaration plugin to retain selected static definitions. All 206 halves find matching-unit recipes. Ten fixed and eleven old versions fail frontend/extraction; both arena halves still stop in codegen. No C was ported or altered. This changes frontend/context representation together; it is not a clean historical-tree replay or isolated configuration repair. The __sched_fork preflight retains the added deadline-state initialization and reaches instruction checking on both halves.

Pair87, ring_buffer_iter_dropped, now passes the verifier in both halves, admits the fixed proposal through differential effects, and refuses the old regression against its fixed baseline. Its fixed query removes the old counter-clearing write, leaving an unaffected read. The preserved-IR checker had marked that remaining read affected and uncovered, so its earlier both-directions refusal cannot be applied here. The verifier still admits the old logic bug. This is one root, not an admitted whole fix: the other selected roots remain refused and its recorded footprint is incomplete.

### Production repair and matched results

The existing AOT census producer now derives object providers from each unit's retained source.bc. LLVM's extractor removes callable definitions and llvm-nm enumerates the remaining original storage, avoiding the bitcode W class's function/data ambiguity and avoiding IR text parsing. This unit-local mapping overrides catalog collisions, including original address-significant and mutable objects. The existing C++ importer alone decides copy permission: only immutable, globally unnamed-address definitions can be copied; other storage retains its Linux binding. The existing --imports interface, frozen packager and normal refresh-imports reuse path are preserved. No new compiler CLI, verifier permission, runtime check, wrapper or separate importer remains.

The final primary comparison uses the actual Python census producer, native-entry packaging and existing source-provider composition in both arms. All 183 packaged cells have identical canonical lowered inputs, native-symbol inventories, packager and target arguments. Original source-constant availability is the intended contrast. Both source-effects executables are retained and byte-identical across these arms. Both verified surrounding controls and completion markers pass in real KVM, without a recorded kernel warning. No pre-fix body executes.

| Phase, denominator103 | Post-fix verifier | Post-fix verifier+effects | Binding stops | Verifier refusals | Frontend/backend stops | Defect-attributed pre-fix verifier refusal |
|---|---:|---:|---:|---:|---:|---:|
| Preserved IR | 1 | 0 | 17 | 84 | 1 | 0 |
| C-context control | 1 | 1 | 15 | 76 | 11 | 0 |
| Final production before | 1 | 1 | 18 | 73 | 11 | 0 |
| Final production after | 1 | 1 | 9 | 82 | 11 | 0 |

The final repair clears **nine fixed-version binding stops**, with **zero admitted gains or losses**: seven reach instruction checks and two reach zero-instruction prechecks. This is a completed production-path repair with no measured admission gain, not a greater whole-image verified-share claim. Its final primary18-to9 contrast is separate from the earlier direct-packager prototype's15-to5. The prototype, current-packager adoption and published-compiler integration all remain in repairs.csv; none increases normal admission beyond pair87. The final Python producer adds native-entry/source-provider preparation relative to the direct-packager control, so their binding distributions must not be pooled.

Effects now run for every verifier-admitted proposed half independently of its partner's verdict, fixing the old-only schedule that could miss the desired old-refused/new-admitted case. The comparator binary is frozen alongside the reader. The complete per-pair table is repair-pairs.csv. All103 remain counted even when C context prevents compilation.

### Boundary, validation and limits

There are **zero defect-attributed verifier catches**. Separately, one normally admitted regression is refused by effects while its matching fixed proposal admits: the ring-buffer query's extra write exceeds the fixed baseline's footprint. This is relative regression-contract evidence for an existing state-side-effect logic defect, not general semantic bug recognition; a pre-fix program accepted against its own old contract remains buggy. No other bug kind is shown selectively caught, and no complete multi-root fix is admitted.

Focused actual-input host controls confirm frozen-packager compatibility, source-local precedence over a conflicting catalog, native binding for the mutable lock-class key, and normal reuse reaching refresh-imports. The first control oracle incorrectly expected package.json to be an object/log field; correcting it to its existing argv-list format passes without changing product behavior. An interrupted production attempt and an argparse attempt during shared-checkout refresh have no completion receipts and are excluded. The final reviewer checks all183 cells, executable identities, markers, controls and counts and reports no remaining code blocker. Core repair adb37b2a21 is pushed.

VERIFY's passing-cohort order is native_sequence 4,956, native_call_contract 4,887, then pointer provenance 3,471. This lane reuses its current-task and source-reader proofs rather than introducing another importer or granting native writers broader permissions. A matching current compiler/full-config integration control now activates the existing source-reader input and still admits only pair 87; it changes compiler, source context and validator together, so it is not an isolated mechanism-gain claim. The earlier VABI SDK had no consumer for the explicit reader input. Three later mixed-plugin replays crashed before export and are excluded from all verifier counts. Running each pass separately succeeded; a coherent five-pass type group then passed the same crashing input and the complete source compiler preflight.

The memory requirement applies before heavy jobs. One earlier replay mistakenly continued after free reported 11 GiB; only its own tree was paused and resumed at 14.1 GiB. The matched phases below recorded free memory and waited for 12 GiB before compilation. No foreign process or Workspace was stopped.

## Selected-root source declaration repair

### Question and setup

Does preserving the actual C types of extern objects let real fixed code advance through the largest native-sequence class without changing verifier permissions? Selected-definition mode had skipped those object witnesses even though it retained root function types. The existing Clang producer now retains them, and the existing unit extractor invokes sourceDeclarationDebug before discarding debug inventories. The reader keeps genuine definitions/descriptions authoritative, retains alias ambiguity and respects explicit empty source metadata. It removes its declaration globals and used-list/CU entries. No runtime code, new permission, fallback, function screen or unsafe C is added.

The two profiles use the same frozen compiler SDK (main 560ae9bb588ccb7aeeb87ca9e91847e96483a918), with a coherent type-pass group and the existing source-reader input. Only units and source-declarations.so differ. Both arms use the immutable full-config validator under /workspaces/uc2-inputs/validator-current: main d5724826bb08309d6f855fb8ca15e4c442421b34, kernel 48d5ee7c7070f5f77ed7f67f4f5d75e1815d54ef. The original configured C snapshots are compiled against that validator's saved Kbuild recipes and headers. Native IR, image, source constants, packaging, guest options and both effects executables are identical between arms. All 206 retained C inputs are byte-identical. This remains the patch-projected collection, not clean historical source trees.

### Results, denominator 103

| Post-fix outcome | Before | After |
|---|---:|---:|
| Normal verifier admitted | 1 | 1 |
| Verifier plus differential effects admitted | 1 | 1 |
| Binding stop | 9 | 9 |
| Zero-instruction verifier refusal | 27 | 20 |
| Instruction-check refusal | 55 | 62 |
| Frontend/backend stop | 11 | 11 |
| Defect-attributed pre-fix verifier refusal | 0 | 0 |

Seven fixed versions reach instruction checking: setattr_prepare, __perf_event_disable, rhashtable_walk_start_check, dentry_create, srcu_gp_start_if_needed, irq_work_sync and bpf_bprintf_prepare. Their next barriers are nullable/scalar pointers, native-input initialization and an incomplete strnchr memory contract. Eight pre-fix versions advance, additionally including __perf_remove_from_context; old precheck refusals fall 29 to 21 and instruction refusals rise 52 to 60. None becomes admitted. This is representation progress, with **zero admission gains or losses**. The verified-share objective remains unmet.

Only pair 87 admits on both halves. Its fixed proposal passes effects and its old regression refuses against the fixed footprint, unchanged from the C-context result. There are zero defect-attributed verifier catches in every recorded bug-kind stratum; kinds remain joined by pair/commit in pairs.csv and fixes.csv. Logic errors still admit, and these runs establish no locking or lifetime guarantee. Trusted versions count as refused here, never as safely admitted.

### Validation and limits

The real-C futex control restores __preempt_count's genuine source debug type, removes all declaration witnesses from the extracted unit, and preserves the executable root body (llvm-diff rc 0). The existing extraction regression checks pass against the frozen SDK; a later live variadic expectation belongs to another lane and is absent from that snapshot. Existing per-CPU instruction/effect controls pass 558 assertions. Four unchanged upstream selftests remain refused in the current KVM validator: out-of-bounds stack write, uninitialized R2, uninitialized return R0 and invalid R15. The historical ten-control getter diagnostic expects an obsolete helper absent from the current image; its retired fixtures and historical receipt are not claimed as a current pass.

Both matrices complete with 183 packaged versions, verified controls before/after, launch return 0, end markers and no recorded kernel warning. Every manifest explicitly requests verified tier. No pre-fix body is published or executed. Independent review checks all 206 rows, every raw receipt, identical packaging arguments/native inventories, compiler deltas and effects identities. The small tables are in repairs.csv and repair-pairs.csv; exact context and excluded attempts are in repair-config.json.

The repair clears seven fixed-code prechecks but establishes no whole-image verified-share gain. MEASURE retains whole-image measurement. A separate plan review rejects another prototype-only replay: existing image-BTF recovery and source-reader importing already work, while signatures cannot supply missing writer, memory, context or lifetime proofs. The next focused candidate reuses the already implemented decoded-CALL declaration restorer in the ordinary assembly path; it is not part of these results. The threat model remains bugs, not malicious authors.

Owned inputs observed after this replay and the next SDK capture: 9,814,583,048 apparent bytes, below the 20 GB limit. No corpus job remains running.

## Storage cleanup, 2026-11-03

Question: which superseded UC2 outputs can be removed without invalidating an active replay?
The cleanup inspected tracked and untracked scripts/configuration, retained input profiles,
and process arguments, open files, working directories and mappings before deletion.
No live reference or process use was found for the two removed directories.
The original sources, current image, current compiler profiles, valid replay phases,
negative controls and all raw verdict logs remain available.

| Removed regenerable output | Allocated bytes removed |
| --- | ---: |
| `real-bugs/compiler-production-before-01` (superseded replay) | 431632384 |
| `compiler-native-readers` (discarded mixed-plugin profile) | 74481664 |
| Total | 506114048 |

The small extract is `storage-cleanup.csv`; the raw receipt is
`results/uc2/storage-cleanup-20261103.json`. These are filesystem allocation bytes,
not the shared volume's before/after free-space delta. Other lanes changed the volume
concurrently. No admission result changed. Rebuilding either deleted directory requires
rerunning its historical compilation/profile assembly; it is not a current replay input.
