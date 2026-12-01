# UC2: paired admission of existing real Linux fixes

## Question

For the change study's existing 100-fix collection, does normal static admission refuse the pre-fix implementation, admit its matched post-fix implementation, and distinguish the actual defect? Which bug kinds are refused or remain admitted on the UC2 path?

The maintainer's 2026-11-03 threat model is **bug detection, not protection against malicious authors**. Logic mistakes remain possible after verification, as do locking and lifetime mistakes outside the modeled contracts. No unsafe code was authored, mutated into new variants, requested from a model, published, or invoked for this study. All pre-fix code is existing archived Linux material.

**Preserved-IR baseline result:** all 103 preserved function pairs were attempted, with zero defect-attributed old-refused/new-admitted pairs. Most outcomes expose import, contract and representation limitations that also reject fixed code. The actual pre-fix `ring_buffer_iter_dropped` logic bug passes the normal verifier; the subsequent effects checker refuses both regression and fix directions. This is useful boundary evidence, not a bug-catch rate or successful fix-deployment result.

## Setup

The original study has 100 change rows. Its principal WK raw archives were permanently lost in the prior cleanup, as [the experiments record](../../../results-archive/analysis.md) discloses. Its committed post-fix CSV survives, but cannot establish how pre-fix code verifies. We instead recover the existing `frontend/` tree from `results/u-global-declarations-20261024.tar.gz` into `/workspaces/uc2-inputs/real-fixes/source-pairs/`. It retains C sources, configured LLVM IR, actual patches, apply receipts, source-span/footprint metadata and old/new direction for **103 function pairs across 79 fixes**. The remaining **21 original rows stay unavailable** in [fixes.csv](fixes.csv), not excluded as successes or synthesized anew.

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

VERIFY's passing-cohort order is native_sequence 4,956, native_call_contract 4,887, then pointer provenance 3,471. This workstream reuses its current-task and source-reader proofs rather than introducing another importer or granting native writers broader permissions. A matching current compiler/full-config integration control now activates the existing source-reader input and still admits only pair 87; it changes compiler, source context and validator together, so it is not an isolated mechanism-gain claim. The earlier VABI SDK had no consumer for the explicit reader input. Three later mixed-plugin replays crashed before export and are excluded from all verifier counts. Running each pass separately succeeded; a coherent five-pass type group then passed the same crashing input and the complete source compiler preflight.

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

The real-C futex control restores __preempt_count's genuine source debug type, removes all declaration witnesses from the extracted unit, and preserves the executable root body (llvm-diff rc 0). The existing extraction regression checks pass against the frozen SDK; a later live variadic expectation belongs to another workstream and is absent from that snapshot. Existing per-CPU instruction/effect controls pass 558 assertions. Four unchanged upstream selftests remain refused in the current KVM validator: out-of-bounds stack write, uninitialized R2, uninitialized return R0 and invalid R15. The historical ten-control getter diagnostic expects an obsolete helper absent from the current image; its retired fixtures and historical receipt are not claimed as a current pass.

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
not the shared volume's before/after free-space delta. Other workstreams changed the volume
concurrently. No admission result changed. Rebuilding either deleted directory requires
rerunning its historical compilation/profile assembly; it is not a current replay input.

## CALL declaration activation and original field-authority transport

### Question and setup

Can two missing connections in the existing production compiler and loader
increase admission of the complete real-fix collection? The first activates the
existing decoded-CALL declaration restorer in the ordinary assembly pass, using
the actual image BTF and registered kfunc set. It preserves the existing List
caller, unique void/no-argument prototype requirement, instruction decoding,
stack and clobber checks. BTF_SET8_KFUNCS is a bit: combined-flags sets must also
be read. No symbol-name exception, new prototype invention or native permission
is introduced.

The second connects the existing original-source field-authority table to AOT
preparation, batching and the final loader. The canonical binder sees final
program BTF and func_info before load flags are recorded. Missing sidecars keep
legacy behavior; a source image supplies one table. Batch inputs and the
existing export cache retain its bytes. Rights come from the original image,
never from the candidate's new stores. This is transport of existing option F,
not a new verifier rule or runtime check. Its existing type-wide permission is
broader than a particular four-byte counter store; value, bounds and modeled
lifetime checks remain necessary.

All 103 pairs remain in each denominator. They refer to **97 distinct roots**,
all present in the original image; original compilation succeeds for all 97.
The shared immutable validator is the full-config image described above. The
CALL arms use one coherent SDK; only assembly.so differs, with the changed
NativeSet API caller also independently built. The field arm reuses the CALL
arm's compiled inputs and changes the loader plus original table. All arms use
the same CPU mask, collected feature table, packaging tools and source effects
reader/comparator. This newly established common baseline differs from the
older source-types phase, so only these adjacent three arms are causal
comparisons. No whole-image coverage command is run.

For the original table, linking the extracted sources stopped on duplicate
init_uts_ns definitions. Source linkage was not changed. The existing
terminal_authority.supplement instead reads original native units followed by
original lowered units, filtered to each unit's own root. There are 3,870
source rows plus 396 terminal rows: 4,266 rows, 69 owners among those 97 roots,
no unrelated owner additions, no complete-image or all-writer claim. Native
image and metadata remain trusted inputs under the bugs-not-malice model.

### Results, denominator 103

| Post-fix outcome | Before CALL repair | After CALL repair | After authority transport |
| --- | ---: | ---: | ---: |
| Normal verifier load admitted | 1 | 1 | 1 |
| Verifier plus differential effects admitted | 1 | 1 | 1 |
| Binding stop | 5 | 5 | 5 |
| Zero-instruction verifier refusal | 20 | 12 | 12 |
| Instruction-check refusal | 66 | 74 | 74 |
| Frontend/backend stop | 11 | 11 | 11 |
| Defect-attributed pre-fix verifier refusal | 0 | 0 | 0 |

The CALL repair clears nine first native-sequence failures; eight fixed versions
reach instruction checks and release_task reaches a missing native contract
before instruction checks. Authority transport clears four first field-authority
failures, exposing two pointer failures and two missing native contracts.
ftrace_find_rec_direct remains refused: its original image body does not write
the counter, so another function's rights must not be granted to its proposal.
The small extracts are call-authority-causes.csv,
call-authority-transitions.csv and call-authority-bug-kinds.csv; repairs.csv and repair-pairs.csv retain all
three phases and all 309 paired decisions.

The final first-refusal distribution includes 41 pointer-provenance, 30 native
call-contract, five BTF-prototype, two call-structure, two memory-bounds and two
native-sequence failures; smaller classes remain in the CSV. Pair 87 remains
the sole admitted root, on both halves. Its fixed proposal passes effects; its
counter-clearing regression exceeds the fixed footprint. This is not verifier
recognition of its logic defect. There is no selective old-refused/new-admitted
verifier outcome, no defect-attributed verifier catch in any bug-kind stratum,
and no complete multi-root fix newly admitted. Logic, locking and lifetime
correctness beyond modeled checks remain unproved.

### Validation, limits and conclusion

Thirty host controls pass through both existing declaration callers, including
the existing downstream set-DF refusal. The focused KVM authority matrix has
eight real-function loads, two verified positive controls, and eight loads of
four unchanged upstream negative programs. The original rawspin body advances
from a field-authority refusal through 21 processed instructions, then fails
the existing post-verifier callable ABI check with EPROTOTYPE (-91). It is
**not** a successful executable admission. Its context_release:lock annotation
cannot substitute for the required verified context-transfer implementation
summary. No context, field, locking or lifetime restriction was weakened to
turn that result into a pass. The ftrace proposal remains correctly refused.
The original uninitialized R2/R0, invalid R15 and out-of-bounds stack cases
stay refused in both exporter arms, without execution or trusted retry.

All three full guests finish with 206 member records, 183 packaged versions,
normal verified controls before and after, launch status zero and completion
markers. No pre-fix body is published or executed. The raw directory is
results/uc2/real-bugs/call-declaration-activation, with separate completed phase
directories beside it. One initial invocation used an existing compilation
output directory and stopped with FileExistsError before any guest; it is
excluded, with its log retained.

The early transport-source.tar.gz predates concurrent census source-section and
scope-record metadata changes. It is not an exact producer snapshot for the
entire matrix. The observed census producer and actual per-cell artifacts are
retained separately; comparisons rely on those actual inputs. Independent review
checks all 183 cells: the after-CALL and authority load.bc, program.o and
packaged object-0.o files are byte-identical. Every authority sidecar matches
the original table. All normalized entry records match across arms after
removing only the authority path. Before/after CALL share the same 185 source
paths (124,327,512 bytes), stages and native inputs; 160 compiled/package sets
are byte-identical and 23 differ. All arms' actual entries carry the same
text_target and scope_records metadata shape. Historical
compiler, source projection and incomplete-fix limits above still apply.

VERIFY's existing passing-cohort ranking identifies native sequences and
native contracts as the large classes; its later reachable-share study also
identifies original write scope and pointer capability as dependencies, not
measured gains. This workstream reuses its mechanisms. These two repairs remove real
pipeline omissions but deliver **zero final admission gain** in this benchmark.
No increase in whole-image verified share is established. The objective of
admitting more real kernel changes remains open; the next repair must target
an actual remaining proof or representation barrier rather than more constant
proposals or a weaker admission policy.

The final retained UC2 inputs occupy **11,471,947,188 apparent bytes**, below
20 GB. All three cohort guests and the later original-storage diagnostic
commands have finished; no UC2 build or guest is left running. Other workstreams'
active guests are not stopped or counted as UC2 jobs.

The next pointer-class investigation already distinguishes a concrete storage
boundary from an absent source type: irq_work_sync's original boot_cpu_data
still has its genuine cpuinfo_x86 source description, but the existing frozen
kernel-global pass reports missing or ambiguous image VAR for that symbol and
__tracepoint_sched_set_state_tp. Their final const-void relocations grant only
scalar addresses. Re-running the same pass on already-relocated prepared IR
adds no binding; that no-op is not a repair. The retained original extracted
source, explicit matching native image and unmodified production pass provide
the diagnostic under call-declaration-activation/global-binding-diagnostic.
This is a dependency investigation, not an additional admission experiment or
permission to treat address bits as typed pointers. The existing global VAR
preparation/storage binder is the owning module; building another importer or
relaxing pointer checks would duplicate or bypass its obligations. No further
full replay is started without a repair of an actual remaining barrier and an
expected admission gain.

## Original write authority: complete class replay

[W whole-class replay](w-authority/analysis.md) records the matched original-table ablation and the common-exporter repair: post-fix verifier + DE 1→1/103; complete native-call-class roots 14→14/4,887, newly verified 0 and lost 0. No defect-attributed pre-fix verifier catch or whole-image share gain is established.

## Original wide-RMW authority on current main

[W wide-RMW replay](w-rmw/analysis.md) reduces field-authority first diagnostics 5 → 3 in the complete 4,887-root class. Verified roots remain 14 → 14, newly 0 / lost 0; post-fix verifier-plus-effects admission remains 1 → 1/103, with 0 established defect-attributed old refusals. The original decoder supplies 548 function scopes with additional exact write spans; no authority or stored-value check is bypassed.

## Current source recovery and replay

On 2026-11-08, phobos job 72 at main 503085488f recovered the exact historical
parent/fix changed files and patches for every retained pair: 103 roots across
79 fixes. The fetch added objects to the existing kernel repository without
changing its branch, index or working source. It did not recover the lost
configured IR or the old patch-projected snapshots. These remain different
input cohorts, and the historical results above are unchanged.

The current replay entry is `recover.py --tree TREE --project --admit-commit SHA`,
wrapped in `flock TREE/.lock` and submitted through the existing job queue.
Recovered inputs and candidate compiler products stay under
`TREE/inputs/real-fixes`. Each actual patch is tried in reverse, then forward,
against the producer's current source with zero patch fuzz; offsets and all
patch diagnostics are retained. A patch that does not apply supplies no paired
current source and is reported as unavailable, rather than as a verifier catch.

The shared `runtime.link.source_proposal` adapter replays that configuration's
actual Kbuild frontend with a VFS overlay, then uses its existing source
extractor and generated make stage rules. Only candidate product prefixes move;
Native, compiler tools, native feature inputs and provider units remain shared.
No whole-image build, private configuration tree, effects checker, trusted retry
or new compiler/verifier/runtime rule is introduced. Both versions are loaded
through the normal production verifier/JIT in KVM, with a retained hex_to_bin
normal-admission control before and after. Neither bug version is attached,
selected or invoked. This stage alone establishes no scope binding, defect
attribution or full M9 acceptance.

Job 74 (main 887c4c4d3c, kernel 8d31d67522) projected 77 of the 79 historical
patches onto the current configured source. The ftrace and verifier fixes
7e65a89124c1 and eaffa1495e4f did not apply completely and retain all failed
hunk diagnostics. No partial patch is counted as a paired current input.

The ring-buffer pilot compiled and packaged all three selected roots on both
sides. Both normal-admission hex_to_bin controls passed. The old and new
ring_buffer_iter_dropped bodies both loaded normally, preserving the earlier
logic-bug boundary: normal verification does not distinguish this defect.
The other two roots, rb_iter_reset and ring_buffer_iter_advance, failed normal
loading on both sides after two or three processed instructions, respectively,
because a loaded ring_buffer_per_cpu pointer remains nullable. Neither is a
defect-selective catch. No pre-fix body was published or executed.

This exposed a diagnostic bug in the common loader/exporter: explicitly
verified loads did not retain the normal-attempt error/log, so their refusals
were labelled pipeline_bug. The common loader now records every normal
attempt; only automatic tier selection performs its existing trusted retry.
The exporter labels those recorded failures verified_load_failed, including
aliases of one loaded program. No admission rule or refusal is added.

The complete current-context attempt is job 76 at main 80a51989c6, with the
retained kernel 8d31d67522. Job 75 failed before make because the timing wrapper
uses the requested target as a log filename and cannot accept an absolute
file target. Thus job 76 still used the retained loader: its normal-load
failures are raw attempts, not validation of the diagnostic-recording repair.
The next build uses the supported export target through the pinned pipeline.

current-pairs.csv keeps all 103 retained roots: five both-admitted pairs,
66 both-load-failed pairs, one failure-to-admission asymmetry, one reverse
asymmetry and 30 incomplete pairs. There are six normally admitted roots on
each side. All 76 completed fix guests passed both hex_to_bin controls. One
other fix guest faulted in native_stack_arg_at while checking a native call;
current-setup.json retains the exact fix, callers and raw trace path. Two fixes
could not be projected. Missing recipes, unavailable roots and backend stops
remain incomplete outcomes, not verifier catches.

The two asymmetric roots belong to 159fdc3e01dc. Moving work from
event_enable_trigger_free into enable_trigger_private_data_free changes which
root loses pointer typing: the new private-data helper fails on a scalar
pointer load while its old body admits; the original wrapper fails while its
new body admits. This is not evidence that verification recognizes the actual
lifetime defect. No defect-attributed old-refused/new-admitted pair is established.
Counts and the five retained export failures are in current-setup.json; no
scope publication or execution of a pre-fix version occurred in this matrix.

Job 78 at main 8c5874d5f5 confirmed that explicit normal-load failures now
retain verified_error and their kernel diagnostic in loads.csv. All paired
outcomes remain unchanged; the native_stack_arg_at fault also remains.

The preceding export job 77 rebuilt the loader successfully, but exposed a
consumer mismatch in that diagnostic change: an automatic program's failed
trusted retry was labelled verified_load_failed because it retained its earlier
normal refusal. The partial-export collector accepts the existing pipeline_bug
label for that path. It therefore omitted the entire affected batch from the
joined export (2054 failure records total), although the guest completed it.
The loader's new label is now limited to explicitly requested normal loads;
automatic attempts keep the existing export protocol. No kernel or admission
behavior changes. This attempt was not linked into a new compiled image;
current-setup.json keeps its failure separately from the retained image cohort.

Job 80 at main a15b5ee651 restored partial-export collection: the joined result
retains seven individual failures rather than losing the complete batch.
The compiled image was still the previously linked one. Maintainer main
24e0270778 now pins kernel 12ee885372, which models missing native-stack
argument state as unknown rather than dereferencing unallocated slots.
The next current replay will use an incrementally updated, matching image pair
with that repair; the earlier fault remains historical evidence in its cohort.

Job 82 rebuilt the shared minimal configuration on kernel 12ee885372 and passed
its boot comparison: 5988 verified, 70280 trusted, 486 native. The joined export
has seven actual per-object failures and no empty failure reason. The 2054-entry
receipt from job 77 was a completed host collection failure, not a partial file
write or a kernel regression: an unsupported label caused an otherwise finished
2048-object batch to be absent from the joined result. Job 80 restored collection.
The function table's retained A/B receipts always contained only five concrete
failures from their original producer; neither cited the 2054-entry attempt.

Job 83 could not revisit the former fault because its failed guest staging
payload still existed. The shared guest launcher now preserves an unfinished
payload/transcript under a failed-attempt name before reusing the stable launch
path. No compiler product or failed-guest evidence is deleted. The targeted
replay preserves other fix outcomes in the complete 103-pair summary.

Before scoped publication of a real post-fix version, --scope-commit invokes the
existing component reader on its full proposed translation unit and matching
Native image. It records the complete discovered inline-holder closure instead
of assuming a named, normally loaded root is independently replaceable. This
preparation alone makes no scoped-execution claim.

Job 85 at main 514e39a907 completed the former fault case on kernel 12ee885372;
no verifier fault recurred. Its updated 103-pair matrix has five both-admitted,
68 both-load-failed, one admission-to-failure asymmetry, two failure-to-admission
asymmetries and 27 incomplete pairs. The asymmetries remain unattributed until
the source defect and rejection paths are reviewed. The post-fix scheduler
closure contains three components with six member instances, rather than an
assumed independently replaceable root.

The refreshed compilation function check, job 86, passed in 4823.81 seconds.
The current test entry now invokes the pinned configuration pipeline itself;
the old external tree lock around job 87 therefore caused a nested lock wait
and termination, not a guest boot failure. That attempt is not promoted to a
passing boot receipt. The retained A/B receipts still reference only concrete
per-object failures from their own qualified cohort.

The scheduler post-fix closure from job 90 includes sched_fork with its
__sched_fork and set_load_weight members, the retired sched_init holder,
and the separately emitted __sched_fork definition. The current scope
preparation compiles every discovered live entry from the post-fix source
through the shared source-proposal rules. The shared source-copy join retains
inline-owner observations and binding targets; init-only holders remain in
the report. Preparation alone is not normal admission or scoped execution.

Job 93 emitted both live scheduler roots but stopped before admission:
sched_fork's proposed __sched_fork declaration kept the two-argument C ABI,
whereas the original image provider had specialized it to a one-argument
fastcc definition. The source-proposal adapter now gives proposed compiled
members precedence in the existing provider map, so a private import uses
its matching proposed body and ABI. All live-holder members are compiled;
unchanged external providers remain the producer's. No ABI check is removed
or added. The shared adapter also runs make from the configured Kbuild
working directory: job 92 exposed generated-header dependencies resolved
relative to the repository instead of that build directory.

Jobs 94 and 95 (9bf90312d2) completed E4 and scheduler-holder packaging.
Normal-load jobs 96 and 97 admitted page_cache_sync_ra (one body) and
fileattr_fill_flags (two bodies). Job 98 admitted the real scheduler fix's
__sched_fork (one body) and sched_fork (two bodies), but rejected the
additionally packaged set_load_weight root on a nullable sched_class pointer.
That helper is a private member rather than a discovered entry. Scope
preparation now packages only the discovered entry roots while retaining all
compiled members as proposed-source providers. This is entry selection,
not a changed verifier rule or trusted retry.

These loads used the current Native image, not a scoped execution test.
The minimal configuration produced by the later config target has no
CGROUPS, EBPFOS_PTVIEW or FUNCTION_TRACER. The scheduler catalog therefore
has no text entry binding for sched_fork, and the source-copy join marked
the prepared text targets false. No empty publication counts as a passed
scope test. The existing compiled image also predates the current native.o;
its 5988 verified / 70280 trusted / 486 native count and seven concrete
export failures do not establish a new matching boot comparison. Runtime
scope tests need a matching image with the actual binding facilities.

Job 99 (fe81a68c2e, current projection on kernel 12ee885372) completed all
103 retained pairs: 5 both admitted, 70 both refused, 1 old-admitted/new-refused,
2 old-refused/new-admitted, and 25 incomplete. The three asymmetries remain
unattributed to their defects; no scope or bug-catch acceptance follows.
The scheduler preparation now emits only sched_fork and __sched_fork entries.

Discovery also exposed a compiler metadata error: the source frontend's
reserved __ebpfos_source_function_type_ and __ebpfos_source_decl_ pointer
variables were being counted as Linux operations tables. Operations discovery
now leaves those declaration/type records to their existing consumers, instead
of inventing dispatch bindings from them. The existing private-holder KVM
regression includes both records and retains its real table and syscall
controls. Its assets now use incremental make targets in the shared tree;
the documented supplied-input variable is read and reader libraries travel
with the dynamic reader.

Job 102 rebuilt the changed reader and job 103 made the fixture assets.
Job 104 ran the real KVM reader controls, then stopped at an old syscall
expectation: task-view discovery now correctly classifies non-syscall entry
instructions as native_instruction, rather than missing_entry. The test now
asserts that exact classification and the helper's independent physical
binding while keeping its syscall-control and metadata/table assertions.

The scope preparer also omitted task_view=True. Its earlier missing text
bindings came from global-mode discovery; private-page publication can use
ordinary instructions and does not require FUNCTION_TRACER. The preparer
now enables the existing per-view discovery mode. CGROUPS and EBPFOS_PTVIEW,
and a matching execution image, remain prerequisites for actual scoped runs.

Job 106 passed the private-holder KVM reader regression (4.27 seconds).
Job 107 repeated the scheduler pair's normal loads with positive controls;
both versions were accepted, so this is still a failed defect-catch case.
Task-view discovery now finds one live sched_fork holder containing
__sched_fork, plus the init-only sched_init holder. The prepared online plan
contains only sched_fork; the synthetic operations holder is gone.

The current publisher uses the existing image-link cgroup rule and the
retained 1024-fork workload, with baseline, concurrent unselected peer,
selected and restored controls. It publishes only the post-fix holder package
with its declared verified tier, records actual link/restore/load results,
and checks workload identities while excluding timings from equality.
It records missing cgroup setup as a failed experiment, not an empty pass.
This first scoped route uses the Native producer image: a matching compiled
image, program-PC engagement witness and defect-selective refusals remain
separate requirements. No pre-fix body is attached or invoked.

Job 110 stopped before scope publication: both scheduler versions failed in
per-root code generation, while the positive normal-load controls passed.
The later scope planner indexed an empty successful-proposal list, masking
the original per-source errors. It now reports those original observations
without treating this as a verifier refusal or reusing a stale scope package.
The shared lowering driver now passes --type-btf after the per-CPU late-binding
change; the previous USECASE tool build was before that change. Refresh the
shared tools through the pinned pipeline before retrying this current adapter.

Job 113 confirmed the code-generation failure: the older bpf-codegen did
not support --type-btf. Job 114 refreshed the shared tools through the pinned
pipeline at 1c05add747. Job 115 then normally admitted both scheduler versions
with passing surrounding controls and compiled the post-fix sched_fork holder.
Its scoped execution attempt stopped before publication: the matching Native
producer configuration has neither CGROUPS nor EBPFOS_PTVIEW, and mounting
cgroup2 failed. This is a missing configuration facility, not a new verifier
failure or a passing scope result. No pre-fix body was published or invoked.

The pair collector now excludes a retained result when the latest replay
failed. Previously an exception before rewriting result.json could leave an
older admission visible in the new summary. Raw results remain retained; the
CSV carries each consumed result's repository and producer kernel identities
so targeted updates do not imply that all 103 rows share one fresh cohort.

Job 128 completed Native metadata refresh at pipeline 5dbd5e7c67 with
kernel d6366ee6e. Job 129 completed all 103 pairs on that configured source;
the outcome distribution stayed unchanged. Repeating the same matrix is not
a defect-attribution result. The collector now retains the actual load tier
and verified errno separately, and reuses the production verifier diagnostic
parser for each rejected half. Missing source/packaging and infrastructure
errors remain distinct. The summarize-only action reads these retained results
without another compile or KVM load; the raw result still holds the full logs.

Job 134 identifies the shared rb_allocate_cpu_buffer packaging failure as
an rb_range_meta ABI mismatch. The proposal calls a three-argument fastcc
body; the original image provider has a four-argument fastcc body after
Native argument promotion. A same-named optimized provider is not the
caller's source ABI. Source proposals now pass the existing callable-symbol
inventory to extraction. In that mode, extraction retains available callees
with private calling conventions or assembly-register ABI, recursively, along
with callees absent from Native. Ordinary C-callable boundaries remain imports.
This closes the private ABI with the originating source body rather than
removing the packager's mismatch diagnostic or adding a check.

Jobs 137 and 138 completed the refreshed E4/E7 normal-load runs. They do not
establish scope selection, application gains, or a newly matching compiled
image; the stored whole-image counts still belong to the older image cohort.

Job 141 clears the private-helper packaging ABI failure in both halves.
The complete log captured by job 145 identifies its subsequent terminal
failure as the missing Native symbol init_completion.__key. The earlier
_printk variadic message is an optional tracing-model note, not the terminal
rejection. The shared diagnostic parser now recognizes that kernel-symbol
binding error and applies its existing unresolved-symbol category.

Job 146 finished the individual load attempts, then its final summary stopped
at Python's default 131072-byte CSV field limit. The collector now accepts
complete producer diagnostics, matching the export reader; summarize-only
can recover the finished observations without another compile or guest run.
Jobs 147/148 prepared E4/E7 through the updated shared extraction path, and
149/150 completed their normal-load runs. Scope execution and measured gains
remain separate from those admission results.

## Restored01 compiled-input retention, 2026-11-22

Question: which already-compiled versions in the103-pair manifest can be loaded
on the final kernel without compiling again, after01 inputs are replaced?
The01 set was restored at07:27;1931 runs its own7538567c23 census. Retention
job1938/trial1795332998405757706 completed07:36:43 with rc0. It copied compiled
objects, loader maps and referenced data to
`/workspaces/store/trees/edit-loop-native/raw/real-fixes-retained-20261122/`,
rebased every map reference and inventoried the copy in
`raw/real-fixes-retained-plan-20261122.json`. Sources/IR were not copied;
no compiler, kernel/image build, guest load or bug-version execution ran.

| Retention observation | Count |
| --- | ---: |
| Requested function pairs / old-new slots | 103 /206 |
| Slots with retained normal-load inputs | 162 |
| Slots without an observed loadable package | 44 |
| Source loader-map paths visited | 479 |
| Distinct compiled object files retained, including controls | 350 |
| Data files retained before rewritten maps | 2060 |
| Source bytes copied before rewritten maps | 21456778 |

Input aliases are resolved before copying;756 `.o` paths in the real-fix input
tree plus an external control reference do not denote757 distinct objects.
The162/44 split is input availability, not verifier verdicts. Missing versions
are preserved in [retained-20261122.csv](retained-20261122.csv), with no rebuild
or source-recovery substitute. Original historical outcome tables above are
not relabelled as final-kernel measurements. Host1939 passes the existing
measurement-I/O node in3.72s, including copy/rebase/source-preservation checks.
Both1938 and1939 have zero CC/LD/AR worker lines.

The only restore handoff is now `raw/01-minimal-work-done.marker`, written
after all01 consumers, including1931 and its row publication, have ended.
It has not been created. Job1937 uses the04 restored marker and requires
no01 inputs. Later real-fix verdict jobs will use the raw copy and the final
04 kernel; retention alone establishes no old/new admission outcome.

Raw-only preparation1940/trial1795333428721852884 completed07:43:50. The
shared map combiner selected one producer map for each stored translation-unit
variant and retained all variants:168 entry loads (84 old/84 new) cover162
available slots. Only logical staged file names change; original object/BTF
bytes remain in the raw copy. `origins.json` links each entry to its pair,
version and producer variant. No final-kernel verdict is inferred from this
preparation or from historical admission results.

Independent job1942/trial1795333635984954429 waits the04 restored marker and
selects c6426300d8. Its census reads
`raw/real-fixes-retained-20261122/normal-loads/plan-000/files.json`, with6144MiB,
4 load workers and60 CPU seconds. Exact make preview returns0 with zero
CC/LD/AR, omits native/input/image/exporter builds and does not read the
current image's constant pools. It needs no01 inputs. Host1941 passes the
existing node in3.85s, including combined-map aliases and preserved object
bytes. The44 missing slots remain in the requested206-slot denominator.

## One reason for each undetermined pair, 2026-11-26

Question: for the 103 retained real-fix pairs, where the analysis said only
that defect attribution is "not established", which single reason does the
retained data settle on? This is a reading of existing inputs, not a new job:
`current-pairs.csv` (outcomes), `inputs/real-fixes/<commit>/current-admission/result.json`
(the verifier's own text per side), the tree's definition census
(`inputs/inventory/{0,1,2}/functions.tsv`, 31,692 names), the image manifest
(`inputs/export/manifest.json`), and the 996-entry executed set of job 2303.

[fix-pair-reasons-20261126.csv](fix-pair-reasons-20261126.csv) has one row per
pair with its class, the census/manifest/executed membership of its function,
both verdicts and the quoted evidence. Ninety-seven distinct functions carry
the 103 pairs; 19 of those functions are not definitions of this image at all.

| Reason | Pairs | What the data shows |
| --- | ---: | --- |
| a. Not in the image's definition census | 19 | No object of the image carries the function, so no version of it could load. Names include `hid_set_field`, the five `ftrace_*` helpers, `byd_disconnect`, `vcs_write`, `mbox_controller_register`, `cppc_set_perf`. |
| b. Same program-entry refusal, function never reached | 58 | Both bodies refuse with identical text; the function is outside the measured executed set, so the changed statement is not what the verifier stopped on. |
| c. Different refusals, each naming a missing input | 4 | `futex_hash_allocate` (old `ldimm64 ... woken_wake_bit_function` vs new `bpf_unspec#0`), `futex_pivot_pending` (option C vs helper), `trace_probe_match_command_args` (`snprintf` varargs vs a 48-byte access at offset 72), `bus_add_device` (option A vs `_printk` varargs). Each refusal names an import or an option, not the fixed statement. |
| d. Same refusal in a reached function | 4 | `release_task` (`bpf_unspec#0`), `prep_new_page` (trusted-pointer math), `vm_normal_page` (`_printk` varargs), `copy_process` (missing `copy_signal.__key`). These are in the 996-entry executed set, so the verifier did stop on them, on the same limit in both directions. |
| e. No load verdict retained | 11 | Three `replay_failed` (guest failure after both sides packaged), eight with no normal-load record for the target (`rb_allocate_cpu_buffer` three times, `adjust_ptr_min_max_vals`, `adjust_reg_min_max_vals`, `create_kmalloc_caches`, `new_kmalloc_cache`, `arena_alloc_pages`). |
| f. Both admitted | 5 | `faux_bus_init`, `dma_map_resource`, `ring_buffer_iter_dropped`, `get_data`, `__sched_fork`: normal verification treats both versions alike, so it has no signal to catch a logic defect. `__sched_fork` is also the bit-precise review's one observed-zero pair (its two halves are structurally identical). |
| g. Asymmetric admission | 2 | `enable_trigger_private_data_free` / `event_enable_trigger_free` (`159fdc3e01dc`): the change moves which root loses typing, not evidence about the lifetime defect. |

All 103 pairs carry one class: a 19, b 58, c 4, d 4, e 11, f 5, g 2. Pair
96 (`__sched_fork`) is the only one whose bit-precise review found zero
change; it is class f here too. The class a and e pair numbers are in the
CSV, and the ten most common functions of each class follow:

- a: `hid_set_field`, `ftrace_free_mem`, `update_ftrace_direct_{mod,del}`,
  `ftrace_find_rec_direct`, `byd_disconnect`, `hprobe_expire`,
  `pagemap_scan_pte_hole`, `cppc_{allow_fast_switch,set_perf}`, then
  `ftrace_graph_{release,write}`, `ftrace_regex_{release,write}`,
  `eprobe_dyn_event_match`, `vcs_write`, `hwp_get_cpu_scaling`,
  `hid_report_raw_event`, `mbox_controller_register`.
- b: 58 pairs on the same text in both directions, and the text names the
  limit: a verifier scope option 16, a C variadic helper the backend cannot
  lower (the printk family) 14, one invalid-memory-access class 12, the
  unknown helper `bpf_unspec#0` 5, a self-recursive call 4, nullable-pointer
  arithmetic 3, one missing per-callsite key symbol, and three single
  occurrences (`ptr_inode` negative access, a `trusted_ptr_` add, an
  `atomic.h` line). No pair's difference reaches the fixed statement.
- c: `futex_hash_allocate`, `futex_pivot_pending`,
  `trace_probe_match_command_args`, `bus_add_device`.
- d: `release_task`, `prep_new_page`, `vm_normal_page`, `copy_process`.
- e: `rb_allocate_cpu_buffer` (three pairs), `adjust_ptr_min_max_vals`,
  `adjust_reg_min_max_vals`, `create_kmalloc_caches`, `new_kmalloc_cache`,
  `__check_buffer_access`, `check_buffer_access`, `check_tp_buffer_access`,
  `arena_alloc_pages`.
- f: `faux_bus_init`, `dma_map_resource`, `ring_buffer_iter_dropped`,
  `__sched_fork`, `get_data`.
- g: `enable_trigger_private_data_free`, `event_enable_trigger_free`. Limit: a class says why the retained evidence does not decide a
pair, not that the verifier cannot in principle. Nothing here was re-run; the
two `replay_failed` pairs and the eight packaged-without-a-target pairs would
need their retained guest transcripts read, which this table does not do.
