# UC2: paired admission of existing real Linux fixes

## Question

For the change study's existing 100-fix collection, does normal static admission refuse the pre-fix implementation, admit its matched post-fix implementation, and distinguish the actual defect? Which bug kinds are refused or remain admitted on the UC2 path?

The operator's 2026-11-03 threat model is **bug detection, not protection against malicious authors**. Logic mistakes remain possible after verification, as do locking and lifetime mistakes outside the modeled contracts. No unsafe code was authored, mutated into new variants, requested from a model, published, or invoked for this study. All pre-fix code is existing archived Linux material.

**Result:** all 103 preserved function pairs were attempted, with zero defect-attributed old-refused/new-admitted pairs. Most outcomes expose import, contract and representation limitations that also reject fixed code. The actual pre-fix `ring_buffer_iter_dropped` logic bug passes the normal verifier; the subsequent effects checker refuses both regression and fix directions. This is useful boundary evidence, not a bug-catch rate or successful fix-deployment result.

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
