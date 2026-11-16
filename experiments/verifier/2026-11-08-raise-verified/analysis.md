# Raising the verified share: one-shot analysis, 2026-11-08

Operator: "让 assistant 思考一下怎样大幅度增加验证? 看看? 这个应该不需要重新走完整的编译测试流程, 只需要改验证器然后不断验证代码就好?"

One assistant run read the phobos-vt minimal system configuration tree and the code, changed nothing. The coordinator confirmed the manifest counts (5,909 verified, 70,152 trusted; 16,179 trusted entries plus 53,973 private copies) and the reload rule at tools/aot/export.py:325. The rest is that reviewer's reading.

1. **Verifier-only iteration is worthwhile, but today’s incremental reload policy prevents it from measuring most improvements. The retained counts also mix entry programs with private subprogram copies.**

I inspected phobos-vt parent `84662f3393`, kernel `12ee88537`, and will parent `937bb2f701`. Phobos’s kernel source matched its persistent tree. No build, load, test, commit or process-control action was run.

At inspection, phobos’s `inputs/export/manifest.json` contained **5,909 verified and 70,152 trusted exported bodies**, rather than the quoted 5,988/70,284. Its timestamp was **2026-11-08 22:11:29 UTC**; `receipt.json` recorded seven failed loads. Thus I cannot honestly classify the quoted 70,284—or claim fresh current-code results—from this artifact.

The distinction matters: those 70,152 trusted bodies represent **16,179 entry-program attempts plus 53,973 private subprogram copies**, which inherit their containing program’s rejection. Verified bodies similarly comprise 5,424 entries plus 485 copies. This propagation is explicit in `tools/aot/export.py:176–199`.

All retained trusted entries have rejection metadata. Grouping by their first terminating diagnostic gives:

| First rejection class | Exported bodies | Distinct entry programs |
|---|---:|---:|
| Pointer provenance | 30,256 | 8,478 |
| Helper `bpf_unspec#0`; all affected objects contain native-sequence markers | 18,457 | 4,441 |
| Call structure, principally recursion | 13,031 | 491 |
| Memory bounds | 2,199 | 1,049 |
| Memory write authority | 1,219 | 324 |
| Offset bounds | 1,057 | 296 |
| Program/context restrictions | 941 | 152 |
| No terminating diagnostic | 552 | 48 |
| Loop bounds | 550 | 276 |
| Register initialization | 427 | 103 |
| BTF prototype | 403 | 100 |
| Verifier limits | 277 | 164 |
| Other/parser ambiguity | 259 | 90 |
| Scalar argument | 221 | 42 |
| Ownership | 174 | 59 |
| Stack | 56 | 21 |
| BTF metadata | 43 | 23 |
| Pointer-member access | 28 | 20 |
| Return ABI | 2 | 2 |
| **Total** | **70,152** | **16,179** |

**These are retained first errors, not a fresh census against the latest verifier.** Comparing `verdicts.json` dependencies with the current `build/kernel/bpf/built-in.a`, **16,047 of 16,179 trusted entries retain an older verifier epoch**; only 132 match the current epoch. All 5,424 verified entries match it.

The full logs survive at:
`raw/verification-kvm/batch-NNN/run/objects/loads.csv.gz`, with another captured copy inside `run-output.tar.gz`. The compressed CSV files total **1,860,031 bytes**. Every trusted manifest row joined to a retained trusted load row; none was missing or tier-mismatched. `failures.json` records unsuccessful loads, not ordinary successful trusted fallbacks.

Logging already copies the rejection before retrying trusted loading (`runtime/link/image_link.c:553–591`), writes it to CSV (`runtime/aot/image_export.c:44–52`), and extracts its cause into the manifest (`tools/aot/export.py:75–101`). Keep this structure. Improve only diagnostic completeness: 552 body rows have no terminating message, and another 54 have an informational “relies on verifier option” line misidentified as the cause. Retain errno, program/entry identity, subprogram/PC when available, raw log and truncation status; use an instruction-tail replay only for ambiguous failures. Current level 4 records statistics and unconditional messages with a reusable 4 MiB buffer (`image_link.c:441–447`).

The paper’s raw sample is **`experiments/verifier/2026-11-03-reachable/sample.csv`**, not the unrelated archived “full-barrier” experiment. I reproduced its 250 rows, 100/150 assembly split, and mechanism incidences. It sampled **19,194 historical trusted names**, not today’s population (`analysis.md:9–17`). Joining those names to the retained current manifest gives **35 verified, 214 trusted, one absent**; the absent name is `native_aot_data`. This is a manifest join, not a new replay. The historical first-error table and projected percentages should therefore not be presented as current distributions.

2. **A continue-after-error diagnostic is feasible, but one “unknown state” continuation cannot reveal an exact complete barrier set.**

The verifier aborts on an instruction error at `kernel/kernel/bpf/verifier.c:20327–20328`. Several barriers happen earlier: BTF/frames, CFG and recursive-subprogram ordering precede the abstract execution (`:23183–23247`); recursion rejects at `:3764–3768`. Simply replacing negative returns with success would operate on partially changed state and miss these earlier stages.

An experiment should reuse the real verifier’s transfer functions and record **barriers plus their dependencies**, rather than pretend every error has a valid continuation:

- Snapshot state before a potentially failing operation; record stage, subprogram, PC, rule family and diagnostic.
- Restore that snapshot before a diagnostic transfer. Failed loads produce tainted unknown results; failed stores invalidate potentially affected memory facts; unknown calls invalidate reachable memory and caller-saved facts.
- Explore both outcomes of tainted branches. Track errors caused by an earlier unknown separately from independent errors; otherwise one missing pointer capability becomes hundreds of fictitious barriers.
- Handle recursive SCCs and independently checked globals explicitly. A skipped recursive edge needs a marked assumed summary, not the ordinary acyclic ordering.
- Mark unsupported transfers, resource exhaustion and unexplored paths **incomplete**. Never interpret an incomplete traversal as an empty barrier set.

Unknown scalars cannot subsequently support pointer accesses; inventing an unknown-but-valid pointer would itself assume away provenance, bounds and lifetime. Consequently this gives a useful approximation and causal graph, **not a guarantee that every future barrier was discovered**. Arbitrary protocol loops and unknown native effects prevent that guarantee.

Keep experimental patches, driver and reports under the existing top-level `verifier/`, manually invoked and disconnected from product builds, as required by `verifier/README.md:3–10`. There is currently only a README there—not a working standalone replay engine. An experimental kernel build can use the existing persistent tree when its owner releases it; it must never publish diagnostic continuations as verified, produce replacement bodies, or become the product default. The exporter already distinguishes `diagnostic_pass` and suppresses exports for diagnostic arms (`runtime/aot/image_export.c:48,63`); the current kernel has no corresponding continuation implementation.

For mechanism selection, let each entry have an identified barrier set \(B_p\). Choose mechanisms \(S\) to maximize entries with \(B_p\subseteq S\), then replay that combination normally. Count both entries and their existing exported-body weights.

I enumerated combinations from the historical CSV. Its best **five-mechanism set** is **native memory contracts + native machine effects + callbacks + mutable static-call bindings + returned-object ownership**: **31/250 conditionally clear**, versus 28/250 for the paper’s first five greedy additions. Adding pointer propagation gives **49/250**; adding write authority gives **68/250**. These reproduce the old model’s conjunction, **not current gains**. Its own report explicitly leaves successor barriers unknown (`analysis.md:50–58`).

3. **There is no defensible current ranking by fully verified gain until those combinations are replayed. The following is an estimated work order; opportunity counts are exact retained first-error counts, not admission forecasts.**

First, the safety baseline is already weaker than several old documents imply. Ordinary native-prototype calls currently retain ABI/result facts without checking their former argument/effect contract (`kernel/kernel/bpf/verifier.c:14755–14803`). Pointer results remain nullable and untrusted; `void *` results become unknown scalars (`:13858–13879`). The old “complete native memory contract” first-error class has disappeared from this retained census. Removing that requirement again is therefore not a useful proposal.

| Estimated priority | Generic mechanism and scope | Evidence for possible full-program gains | Safety, estimated change size, main risk |
|---|---|---|---|
| 1 | **Verifier only:** preserve existing pointer/ABI facts through spills, reloads, argument areas, aliases and results; consume contracts already present | Among trusted bodies in programs **without native-sequence markers**, 9,644 first reject on pointer provenance. Actual net gain unknown. Historical P alone cleared four additional sampled requirement sets. | Preserves existing bounds/provenance obligations if it recovers real facts. **Estimate: 200–800 lines.** Risk: converting lost information into invented capability. |
| 2 | **Verifier only:** recursive-global summaries, loop convergence and necessary budgets | The same marker-free pool has 1,676 call-structure, 327 loop and 216 limit first failures. Actual net gain unknown; these remain conjunctive with memory barriers. | Precision/budget improvements preserve safety. Assuming native protocol progress gives up termination proof; accepting unrestricted recursion also gives up finite-stack assurance. **Estimate: 500–1,500 lines.** Deleting the recursion rejection alone is insufficient. |
| 3 | **Verifier where facts exist; otherwise compiler output:** enclosing-object/flexible-array extents, pointer-field capability and writable-region propagation | Marker-free bodies have 1,183 memory-bound, 460 offset-bound and 477 write-authority first failures. These are opportunities, not 2,120 promised admissions. | Existing allocation/offset evidence can preserve bounds. BTF size alone proves neither allocation extent nor writable lifetime. Source-derived assumptions make the result conditional on source invariants. **Estimate: 500–2,000 lines across consumers/producers.** Risk: treating a subobject as its enclosing allocation. |
| 4 | **Verifier plus generic metadata/ABI emission where missing:** callback prototypes, return provenance, stack/value arguments | Marker-free bodies include 152 BTF-prototype first failures; additional ABI effects hide inside pointer and initialization classes. Existing ABI support is substantial (`docs/design/compilation.md:33–50`), so replay before extending it. | Typed calls can retain argument/result shape; BTF alone cannot establish target effects, ownership or lifetime. **Estimate: 200–1,000 lines per missing generic ABI family.** Risk: granting pointer authority to integer-shaped records. |
| 5 | **Compiler output plus existing verifier semantic machinery:** replace opaque assembly with faithful BPF/KOperation forms, generically by instruction semantics | **8,512 trusted entry programs, containing 55,312 trusted exported bodies**, have native-sequence markers. Most are currently masked by another first error. Full-program gain remains unknown. | Must preserve memory, atomicity, flags, context and goto effects. Accepting the blob merely because masks/BTF exist does not prove those effects. **Estimate: thousands of lines across instruction families.** Main risk: semantic mismatch. Requires relowering/re-emission. |
| 6 | **Compiler/source-derived contracts plus verifier consumption:** compose native result provenance/extents, callbacks, binding and effect summaries | The historical five-family bundle above conditionally clears 31/250; with P/W, 68/250. Its late ownership step contributes 127 only after ten preceding capabilities—not independently. No current-image gain estimate is justified. | Trusted source contracts can establish conditional body proofs. They do **not** prove native callees’ memory effects or lifetime discipline merely by declaring them. **Estimate: thousands of lines.** Main risk: disguising assumptions as established safety properties. |

`native_stack_arg_at` is worth examining as part of priority 1: an ungrown slot now becomes unknown, a genuine spilled register retains its state, and zero bytes retain zero (`kernel/kernel/bpf/verifier.c:10321–10358`). Turning its unknown result into a typed pointer merely from the formal parameter would increase acceptance by assuming the caller supplied that capability. That is a changed guarantee, not improved precision.

**Verifier-only ceiling:** my ELF scan found 7,667 trusted entry programs without native-sequence markers, covering 14,840 trusted bodies. Under current packaging, treating every included opaque sequence as an unresolved obligation, the optimistic marker-free envelope is therefore **13,091 accepted entries** or **20,749 accepted exported bodies**—about **2.41× and 3.51×** the respective retained verified counts. The body share would be **27.28% of this manifest**.

This is an **estimated operational ceiling**, not a theorem: dead fragments, more precise reachability or changed packaging can move it, and later barriers can make achievable gains much smaller. It is nevertheless strong evidence against expecting verifier-only changes to verify almost the entire existing representation. Native-sequence records explicitly contain **no proved byte semantics** (`kernel/include/linux/bpf_native_seq.h:7`; `runtime/link/native-sequence.md:3–13`). The normal instruction dispatcher sends that pseudo-call to helper handling (`verifier.c:20145–20149`).

**Verifier-plus-compiler ceiling:** no sampled function was proved permanently unverifiable, but no measured percentage near 100% is supported either. The old model conditionally clears 246/250, leaves four unresolved, and assumes no new barriers (`2026-11-03-reachable/analysis.md:60–98`). The long-term ceiling is all faithfully emitted bodies; backend/JIT failures and functions with no BPF form need those emission limitations fixed too. The quoted native 484 cannot disappear through verifier relaxation.

4. **Today’s edit loop does more than “rebuild verifier, re-verify,” and normally does not retry unchanged trusted programs.**

After editing `kernel/bpf/verifier.c`, the ordinary `tree.mk` path does:

- **Native:** sync into the persistent kernel tree; Kbuild recompiles dependencies and relinks the full-LTO native image/BTF/bzImage. `build.py:245–280` also captures native object/IR products. Rebuilding only `verifier.o` cannot change the verifier running inside KVM.
- **Units:** native-image changes trigger feature capture and linked-IR extraction. Per-unit outputs preserve unchanged bytes/timestamps, so changed verifier source functions need lowering; unrelated units should remain reusable (`tree.mk:65–76`; `units.mk:35–50`).
- **Census:** a changed `native.o` invokes census even if BTF is unchanged. Per-package reuse compares its units/providers/bindings/tools. **Changed `native.btf` invalidates every successful package**, because it is a shared dependency in `census.py:264`, tested at `:63–72`. It does not itself invalidate every earlier lowering stage.
- **Pools/bindings:** census touches `preparation.csv`, waking pool preparation. Per-entry timestamps permit reuse, and unchanged bound bytes preserve their timestamps (`tree.mk:119–136`; `prepare_image_inputs.py:17–49`). Actual BTF/binding changes can require widespread re-emission.
- **Loads:** `reload_plan` reloads changed object/plan/driver/config/frame/pool inputs, every tier after JIT-input changes, and **only previously verified entries after verifier-only changes** (`export.py:304–328`). Collection-code changes can recollect exports without loading them again (`:258–263,329`).

Therefore **a relaxation does not retry unchanged trusted programs**. They retry only through another invalidating input. Conversely, a verifier change that shifts BTF and consequently changes bound objects may incidentally reload them. That incidental coupling is not a correct relaxation-measurement policy. Also, `VERIFIER` is the broader BPF `built-in.a`, not just `verifier.o` (`tree.mk:143`).

The shortest correct development loop should be:

1. Reuse phobos’s existing minimal tree and fixed corpus. Build **native only**, e.g. the existing `make -f tools/aot/tree.mk T=… JOBS=24 native` target. Do not enter `export`/`boot`, which pull in the earlier stages.
2. Reuse existing prepared objects when their BTF bindings remain compatible. If native BTF/bindings changed, run the existing late packaging/binding path from retained lowered units; **no source relowering is necessary for unchanged units**.
3. Extend the existing exporter/loader with a diagnostic **normal-verification-only** mode: attempt every entry, including all previously trusted entries; record failures and continue to the next object; perform no trusted retry, JIT-object export, host object finishing, AOT link or workload boot. Never attach these programs.
4. Keep success/failure, first diagnostic, elapsed verification time and incomplete/load-infrastructure failures separately. Join verdicts back through the existing program/body mapping. Recheck prior verified entries too, because changed state tracking can regress them.

A native guest boot is still needed to run the rebuilt verifier. Also, an ordinary successful `BPF_PROG_LOAD` invokes the JIT internally: `bpf_check()` calls `__bpf_prog_select_runtime` at `kernel/kernel/bpf/verifier.c:23370`, and this configuration has `CONFIG_BPF_JIT_ALWAYS_ON=y`. **Skipping JIT export is straightforward; a literally verifier-only kernel call is not an existing interface.** Do not add a product bypass merely to eliminate that last cost.

**Timing estimate:** phobos native-stage logs show **135–199 seconds** for several incremental changes; those are whole native-stage observations, not isolated verifier-build benchmarks. Retained rejection logs contain **3,860.7 seconds of verifier time**—64.3 CPU-minutes—with **21 attempts over 60 seconds** and a **292.5-second maximum**. The ideal 24-core throughput lower bound is already about 161 seconds, and the longest attempt cannot be divided across cores. Existing batch timings also spend roughly **44–116 seconds finishing exports**, work the proposed loop removes.

Budget **an estimated 6–15 minutes per whole-corpus iteration when BTF is stable**, with potentially longer iterations after widespread rebinding or newly exposed expensive proofs. A three-minute guarantee is unsupported. Building this loop requires the incremental native bzImage and one rebuild of the existing userspace loader/exporter with the diagnostic mode—not a new compiler or private build tree.

After the mechanisms compose, perform **one normal full pipeline run**: update changed source units and bindings, retry all relevant trusted entries normally, export the actual accepted/JIT bodies, link and boot, compare workloads, and run the established measurement command. Pre-boot normal acceptance can count as build-time verified; “running verified” requires the booted-image evidence (`docs/measurement.md:12–24`). Diagnostic continuation passes never count.

Commands used included both supplied wrappers with `git log`, `nl -ba … | sed -n …`, `git grep`, `readelf -SW`, and in-memory Python CSV/JSON/ELF inspection. The decisive computations were `Counter(entry['verifier_rejection']['class'])`, grouping manifest objects by `(batch, entry-program)`, joining those keys to `loads.csv.gz`/`verdicts.json`, scanning executable ELF sections in eight-byte slots for `code=0x85, src_reg=5`, enumerating mechanism subsets from `sample.csv`, and summing retained `verification time … usec` records.

5. **Tomorrow morning:** first make the existing loader support a normal-verification-only census that retries every trusted entry and preserves complete first-error evidence, then run it once against the current minimal native kernel and retained compatible objects. Establish separate entry-program and exported-body results, including failed/incomplete loads. Start with genuine pointer/ABI fact propagation in the marker-free pool; replay each combined change against the entire corpus before selecting the next mechanism. Use continuation diagnostics only to explain remaining conjunctions. This gives the operator the requested fast verifier loop without repeatedly relowering the kernel, while keeping opaque assembly and assumed native effects out of claims of newly established safety.


## VERIFIED lane: fresh normal-verifier baseline, 2026-11-09 00:42Z

Question: how many entries in the prepared minimal system corpus pass the
current normal verifier, with every old trusted entry retried?

Parent `741a5879a1`, kernel `12ee8853728bc0967ca72ce44d7405967ebc1f47`;
phobos-vt tree `/workspaces/store/trees/edit-loop-native`; queued job 88,
2026-11-09 00:35:21Z to 00:42:09Z. The ordinary native guest ran
`BPF_PROG_LOAD` on every prepared entry, without a trusted retry, JIT object
export, AOT link, program attachment or workload boot. The kernel still JITs a
successful normal load internally. Native and the userspace exporter were the
only build stages; the log shows no unit lowering and unchanged native BTF.
The focused export test module passed 12 tests.

| Fresh outcome | Entry programs | Prepared/load function bodies |
|---|---:|---:|
| Verified | 5,348 | 5,833 |
| Rejected with a first diagnostic | 15,780 | 68,123 |
| Incomplete diagnostic | 89 | 627 |
| Load infrastructure failure | 0 | 0 |
| Total | 21,217 | 74,583 |

`baseline.csv` contains the complete first-error table, split by native-sequence
presence. The largest marker-free class is pointer provenance: 5,249 entries,
9,500 bodies. Marker-free memory bounds follows with 886 entries and 1,154
bodies. These are first barriers, not predicted admissions.

The corpus at job start differs from the reviewer's 22:11Z manifest and the
21,610-entry plan inspected when this lane began: it now has 21,217 entries.
The retained normal-export manifest now contains 5,348 verified entries / 5,833
bodies and 15,862 trusted entries / 68,729 bodies. All 5,348 retained verified
entries passed the fresh census. The difference from the earlier 5,424 verified
entries is a changed input population, so this is not a same-cohort verifier
gain or regression claim. Subsequent rules compare against this fresh complete
accepted set as well as the retained exports.

The body census uses libbpf's `func_info_cnt` submitted to the normal load;
pre-load failures fall back explicitly to prepared ELF function records. Every
entry present in the retained export has exactly the same body weight in the
census. Seven entries absent from that export account for all 21 extra bodies:
its export has 74,562 bodies versus this census's 74,583. Census acceptance does
not claim that those rejected/incomplete bodies were exported. Raw evidence:
`raw/verified-census-20261109T003548Z/` (receipt, entries, accepted set, diagnostics,
separate incomplete/infrastructure rows, and all eleven guest batches);
`raw/steps-verified-census-baseline/verified-census.log`.

Next: inspect actual bytecode and verifier state for the marker-free pointer
class. Reads through erased `void *` fields and absolute MMIO integers cannot
be promoted by a formal parameter's nominal type. Native-sequence bytes remain
outside verifier-only admission work.


Diagnostic follow-up: a rejected census entry now reuses the existing normal
instruction-tail replay at log level 5, retaining the first normal load's
errno and verdict. It never enables the trusted flag and never exports either
attempt. Successful entries still run once with the statistics-only log. The
CSV records whether the diagnostic replay exhausted the log buffer. This
recovers PCs and register/spill state for selecting a precision rule; it is
not diagnostic continuation and it cannot turn a refusal into acceptance.


## Caller-context precision rule under evaluation

The instruction-tail replay (job 91, parent `73ab76aa0f`, unchanged kernel)
reproduced exactly 5,348 accepted entries / 5,833 bodies, with no accepted-set
regression on all 21,217 entries. Refined first diagnostics now put 5,283
marker-free entries / 9,565 bodies in pointer provenance. Classification can
change when an instruction tail distinguishes a preliminary note from the
actual failure; accepted/rejected first-attempt verdicts are unchanged.

47 marker-free entry programs first fail with an actual stack pointer passed
to a global subprogram whose independent BTF interface expects a typed object.
The caller has initialized the object and holds its real pointer/spill facts.
An interface mismatch need not end the proof: instead of using a global
summary, the proposed generic rule runs the existing static/caller-context
body verification with those actual facts. All body accesses, actual callee
results, native effects, reference handling, recursion checks, lock/sleep
restrictions and combined stack bounds still use the existing paths. No
formal type creates a capability. This does not promise 47 admissions;
successor barriers must still pass the full census.

Six normal-load controls cover a real stack argument, a spilled/reloaded alias,
an out-of-bounds read, an integer address with no pointer fact, a callee's actual
write into caller storage, and a nested global call. The two unsafe controls
are load-only. These tests use the existing production exporter, with trusted
retry and JIT object export disabled. Actual KVM results and whole-corpus gain
remain pending until the queued proof finishes.

Coordinator sentence to record if the whole-corpus result admits the rule:
"When a caller does not satisfy a global subprogram's abstract argument
contract, that call may be verified in its actual caller register and stack
state instead of using an independent summary; all ordinary body, resource,
recursion and stack checks still apply."


Focused-proof input repair: job 100 built kernel `0def512d7`, then stopped
before its census. All six fixture objects used the same plan target name,
which the production loader rejected while reading the plan (export.rc=2,
empty loads table). No verifier outcome follows from that failure. The control
builder now derives a distinct compiled entry/target name from each case
number. Raw failed inputs and loader output remain in
`raw/verified-controls-20261109T053231Z/`; the rerun keeps the same verifier rule.


Job 101's actual normal-load controls matched all six expected verdicts:
four safe entries admitted, the out-of-bounds entry and scalar-address entry
rejected. The out-of-bounds diagnostic explicitly enters caller context and
then rejects its actual stack access at offset zero. The additional success
log assertion failed because do_check_common resets successful level-4 proof
logs before final statistics. Absence of that trace is unknown, not zero
caller-context calls. The collector now records that uncertainty; the focused
proof asserts the path on the fully logged out-of-bounds control while keeping
all four positive and both negative verdict obligations. Raw evidence is
`raw/verified-controls-20261109T053431Z/`. The kernel rule is unchanged and its
whole-corpus gain remains pending.


## Caller-context rule accepted by the fixed-cohort census

Job 105 succeeded on parent `030df7a5a2eed923ef34c286766d3239f9374a4d`,
kernel `0def512d7119be338ad8a2fe4462fdbe71ecd405`, from 05:38:55Z to
06:01:55Z on 2026-11-09. The existing KVM loader passed all six controls
(four admitted, two rejected), including the actual caller-context bounds
rejection. The full census then loaded the same 21,217 entries / 74,583 bodies
as job 91. Its accepted set contains every prior accepted entry: zero
regressions, 25 newly accepted entries / 52 bodies. Verified is now 5,373
entries / 5,885 bodies (fresh baseline 5,348 / 5,833). This remains a different
population from the original 5,424-entry manifest.

| Outcome | Entry programs | Bodies |
|---|---:|---:|
| Verified | 5,373 | 5,885 |
| Rejected with first diagnostic | 15,580 | 67,075 |
| Incomplete diagnostic | 264 | 1,623 |
| Load infrastructure failure | 0 | 0 |
| Total | 21,217 | 74,583 |

`caller-context.csv` records all first-error classes. The largest marker-free
class remains pointer provenance: 5,219 entries / 9,333 bodies. All 25 gains
are marker-free. The prior first diagnostics for these gains were 23 untrusted
pointer/interface mismatches and two modified-untrusted-pointer/interface
mismatches. The actual body, rather than a nominal formal type, supplied the
proof. The motivating 47 stack-interface failures were only first barriers;
this census supplies the admission result.

Incomplete diagnostics rose from 119 to 264 entries: 148 prior rejections
became incomplete and three prior incomplete rows now carry a diagnostic.
These entries are not counted as accepted or attributed an unobserved safety
failure. Successful proof logs are reset by the kernel, so accepted
caller-context trace counts remain unknown. No claim is made that every
accepted entry exercised the new path.

Raw evidence: `raw/verified-census-20261109T055134Z/`,
`raw/steps-verified-caller-context-proof/`, and
`raw/verified-controls-20261109T053908Z/` beneath the shared tree. The native
BTF changed after the verifier rebuild, so the existing preparation/binding
path refreshed the prepared objects without a units target or source-unit
rebuild. No trusted retry, JIT object export, AOT link or workload boot ran.
The coordinator sentence above can now be recorded for the admitted rule.
Next, inspect the remaining marker-free pointer failures for facts lost across
spills, aliases and calls; nullable, native-output and erased-pointer facts
remain obligations, not assumptions.


### Matching stack-memory interfaces: next precision experiment

The accepted caller-context rule still lets matching byte-memory interfaces
clobber stack state before independent proof. Current tails contain 114
marker-free entries with a global summary near a stack operand (75 first fail
pointer provenance); this is a diagnostic candidate set, not an admission
forecast. In `virtqueue_resize_split`, for example, a matching call changes
initialized local slots to unknown before later use. Other candidates still
need native allocation provenance or bounds and may remain rejected.

The next rule selects actual body proof before summary matching when an actual
register argument carries PTR_TO_STACK. Existing BTF ABI locations identify
which physical register words are operands; they grant no pointer type or
capability. Existing global lock/sleep restrictions and the caller-context
body/resource/recursion/stack path remain. Native calls reached inside that
body retain their normal clobber transition. Stack-passed operands alone do
not trigger this selection: their value-copy precision remains separate.

The same focused guest test gains two controls: a matching writable-memory
interface whose actual body only reads a pointer spill must preserve that
spill, while an actual body that overwrites it with integer 7 must make its
subsequent dereference reject. These distinguish actual effects from silently
assuming a global callee is read-only. All previous six verdicts remain
required. Whole-corpus acceptance and regressions are pending the next job.


Job 111 built kernel `83e486c03` successfully, then stopped on control 6:
its volatile read returned the pointer bits stored in the caller spill, and
the existing exit rule rejected returning a stack pointer. The caller ignored
that result, but the verifier correctly still enforces the exit rule. Seven
other expected verdicts matched, including both earlier unsafe controls and
the actual write that destroys the spill. The positive fixture now retains
the volatile read and returns constant zero. This removes an unrelated return
obligation from the intended spill-preservation control; no kernel rule is
changed. Raw evidence is `raw/verified-controls-20261109T061729Z/`.
The full census did not start, so this job supplies no admission gain or
regression result for `83e486c03`.


### Job 116: full census interrupted; refine before acceptance

All eight focused controls passed. The full run reached ten complete batches;
batch 009's guest suffered a NULL dereference in bpf_mark_chain_precision,
leaving 1,973 entries without captured outcomes. Raw evidence is
`raw/verified-census-20261109T064713Z/`, including the failed guest serial log.
The joined 4,960 verified entries / 5,584 bodies are partial and cannot accept
the rule. Of the previous accepted set, 473 rows are unobserved in the failed
batch and three have actual failed loads elsewhere. The completed batches
contain 63 newly accepted entries (61 prior pointer failures, two bounds),
which is feedback only. The apparent corpus body total 74,588 includes five
extra ELF fallback bodies in the missing batch; it is not a corpus change.

Two actual regressions expose precision backtracking that still assumes every
global call used an independent summary. It sees real callee instructions,
but fails to leave the callee backtrack frame. The interrupted guest's crash
also occurs in precision backtracking. Backtracking now follows the actual
instruction history: an adjacent continuation uses the global-summary rule;
a recorded callee path uses the existing ordinary frame rule. All existing
precision, register and stack obligations stay. Two controls force precision
across the callee return into a variable stack index; the bounded index must
pass and the wider index must reject.

The third actual regression is an unaligned stack load after a native output
call erased every stack value. Selecting caller-context for that scalar-only
storage recovers no pointer fact and adds a compiler-alignment barrier. The
selection is narrowed to actual constant-address stack operands whose
reachable complete slots hold a real pointer spill, using existing frame,
offset and slot state. It therefore addresses pointer provenance directly;
scalar-only/unknown storage keeps the prior summary path. It does not grant
alignment, pointer identity, lifetime or native output facts. No alignment
rule is removed. This reworked rule still requires a complete census gain and
comparison with job 105's accepted set before acceptance.


Job 121 stopped during incremental native compilation, before any new KVM
verdict. The spill-selection patch mistakenly referenced bpf_reg_state.off,
which this pinned kernel no longer contains. The actual pointer arithmetic
and stack-access code keeps the entire offset in var_off. Selection now reads
that existing representation directly; it creates no address or type fact.
The backtrack-history rule is unchanged. The build diagnostic is retained in
`raw/steps-verified-spill-history/verified-controls.log`. Whole-corpus gain and
regressions remain pending; job 105 is still the latest complete census.


Job 123 built kernel d6366ee6e successfully. Nine of ten focused verdicts
matched, including the new caller-context scalar precision control. Control
9's mask of 15 allowed reads beyond the eight-byte C array but still within
the allocated BPF stack frame; the stock verifier tracks stack-frame bounds,
not C stack subobject bounds. Accepting that load is not evidence of a
frame-bounds failure. The negative fixture now uses mask 255, whose possible
offset crosses the complete allocated frame. The kernel is unchanged. Raw
controls are `raw/verified-controls-20261109T072709Z/`; the full census again
did not start. This correction tests the verifier's actual memory guarantee.


## Completed spill/history census, job 126

Parent 4df37aa3dc, kernel d6366ee6e, 2026-11-09 07:28:58Z--07:52:10Z.
All ten KVM controls pass. Every one of the 21,217 entries has an outcome;
there is no interrupted guest. Verified is 5,386 entries / 6,086 bodies,
a net increase of 13 / 201 over job 105, or 38 / 253 over the fresh baseline.
`spill-history.csv` records the whole-image table; `spill-regressions.csv`
records every lost previous admission, rather than hiding those rows.

| Outcome | Entry programs | Bodies |
|---|---:|---:|
| Verified | 5,386 | 6,086 |
| Rejected | 15,328 | 62,701 |
| Incomplete diagnostic | 119 | 685 |
| Load infrastructure | 384 | 5,126 |
| Total including marked ELF body fallback | 21,217 | 74,598 |

There are 76 new admissions / 282 bodies
and 63 lost prior admissions / 81 prior bodies.
Of those losses, 61 fail native symbol resolution (ENOENT), and two fail at
callback address instructions before reaching a caller-context call. Late
preparation changed their native boundaries: private Source names such as
`init_once.15329` no longer match the resident symbol inventory and become
compiled global callbacks. The stock static-callback rule then rejects them.
These are observed regressions in the complete census; neither their recovery
nor zero regression is claimed. Likewise the 76 gains are a joint observation
of verifier and refreshed binding inputs, not an isolated 76-entry causal
estimate. The net whole-image count does increase. The 15 extra total bodies
are explicitly marked prepared-ELF fallback weights where no load func_info
was available; they do not establish 15 new exported bodies.

The earlier precision-backtracking failures and interrupted guest did not
recur. Scalar-only/unknown stack inputs retain summary verification, while
real pointer spills select actual body proof. The rule has whole-image gain;
its accepted-set comparison retains the binding regressions as a separate
remaining compiler/input obligation. Native-sequence entries remain outside
admission work. Marker-free pointer provenance is now 5,009 entries / 8,805
bodies. Raw: `raw/verified-census-20261109T074138Z/` and
`raw/steps-verified-frame-index/`.

Coordinator implementation request (no design edit by this lane): "Late
binding must identify private native functions and data by their existing
source declaration and compilation-unit identity, then bind the current
resident symbol spelling; a linker-assigned numeric suffix must not select a
different provider or become an unresolved native symbol after a verifier-only
relink." This census has 384 load-infrastructure entries / 5,126 fallback/load
bodies and two prior accepted callback-address failures needing that binding
repair. Do not drop the callback-static rule or guess a numeric suffix.

Next precision class: 94 marker-free entries / 106 bodies first reject an
immediate pointer bit mask (usually page-offset extraction). A masked address
can be a bounded scalar without being a dereferenceable pointer. The existing
privileged allow_ptr_leaks policy already permits address disclosure; the
next candidate will preserve that policy and ordinary scalar bounds while
withholding every pointer capability from the masked result.


### Immediate address-mask scalar precision candidate

For an ALU64 AND with a nonnegative immediate on the existing allow_ptr_leaks
path, forget the destination pointer state and run the existing scalar AND
transfer function. The actual output bits are a subset of the mask, regardless
of the unknown absolute address. No base address, offset, pointee, reference,
nullability, lifetime, write authority or alias identity is inherited by the
result. Other copies of the original pointer keep their own existing state.
The policy that prohibits address disclosure for unprivileged programs stays
unchanged, as do all direct dereference rules. Other pointer ALU operations
and negative masks retain their old behavior. No formal BTF type supplies a
capability, and no native effect is omitted.

The same focused KVM test now includes an actual spilled stack address masked
to 0..7 and used as an index into eight allocated stack bytes (must pass),
and an address masked to 0..4095 then directly dereferenced (must reject as a
scalar). They check scalar range recovery and absence of pointer capability.
All ten earlier verdict obligations remain. Whole-corpus gain and regressions
will be compared with job 126, while retaining its 63 losses relative to job
105 as reported binding obligations rather than erasing them from history.


Job 131 built kernel 1985f881c and reproduced eleven of twelve expected
verdicts. The new pointer AND really produced scalar bounds 0..7, and its
direct-dereference negative remained rejected. The positive then failed an
independent LLVM idiom: aligned stack-base plus masked index was combined into
pointer OR, which the unchanged verifier rejects. Its stack base now crosses
a volatile scalar spill so LLVM retains ADD. This isolates actual mask range
recovery and preserves the pointer-OR rule. Raw controls:
`raw/verified-controls-20261109T082032Z/`; full census did not start.


## Immediate address-mask rule accepted: job 133

Parent 2cdc0eb083, kernel 1985f881c, 2026-11-09 08:22:59Z--08:33:22Z.
All twelve focused verdicts pass, including bounded scalar indexing and the
rejected masked-address dereference. On all 21,217 prepared entries the census
admits 5,484 / 6,188 bodies: +98 entries / +102 bodies over job 126, with zero
new accepted-set regressions. All gains are marker-free pointer-provenance
failures. Of the prior first barriers, 86 were explicit pointer AND refusals;
twelve were nullable pointer-arithmetic refusals. Bit extraction itself needs
no nonnull address, and the result still has no pointer capability.

| Outcome | Entry programs | Bodies |
|---|---:|---:|
| verified | 5,484 | 6,188 |
| rejected | 15,236 | 62,606 |
| incomplete | 113 | 678 |
| load_infrastructure | 384 | 5,126 |

`address-mask.csv` is the full ranked table. Existing load-infrastructure
failures are exactly the same 384 entry objects as job 126. The historical
63 lost job-105 admissions remain recorded: this rule does not repair their
private-symbol/callback binding. Relative to the fresh 5,348 / 5,833 census,
the current net gain is 136 entries / 355 bodies. The original 5,424 / 5,909
manifest belongs to a different population; exceeding that entry count is
not a causal comparison with that manifest. Total body weight remains 74,598,
including marked prepared-ELF fallback for load-preparation failures.

Raw evidence: `raw/verified-census-20261109T082329Z/` and
`raw/steps-verified-mask-add/`. There was no Source-unit rebuild, trusted retry,
JIT object export, AOT link or workload boot. The normal successful load still
runs the kernel's ordinary JIT. Caller-context trace counts on accepted loads
remain unobserved rather than reported as zero.

Coordinator sentence for the accepted precision rule: "On the existing
privileged address-disclosure path, an ALU64 AND with a nonnegative immediate
may discard its pointer state and use the ordinary bounded-scalar transfer;
the result carries no pointer, lifetime or write capability."

The next concrete remaining result-provenance barrier has three marker-free
entries / 29 bodies. Their actual return registers point to frame zero while
returning from a deeper frame. That ancestor remains alive; the current
blanket stack-pointer return refusal loses this existing lifetime fact. Any
candidate relaxation must still reject the exiting frame's own address and
retain bounds, reference and callback-result rules.


### Live ancestor-frame result precision candidate

The next rule uses the existing stack pointer's frameno. On a normal callee
return, only a strictly older frame survives; pointers to the exiting frame
or any non-ancestor retain the existing refusal. An actual pointer to an older
frame returns unchanged, with its offset, bounds, alias identity and lifetime
origin. No formal return type supplies a pointer capability. Callback scalar
result restrictions, reference accounting and ordinary stack access rules
remain in their existing paths. This addresses the three actual ancestor
return barriers in the current census rather than admitting native effects.

Three normal-load controls add direct return of a caller-owned pointer,
return of a callee-owned pointer (must reject at return), and return through
two nested callees to the still-live grandparent frame. They use a real spill
and dereference the returned pointer only in the two safe controls. The same
focused guest test retains the prior twelve obligations. Whole-corpus gain
and regression comparison against job 133 remain pending.

Coordinator sentence if admitted: "A callee may return an existing stack
pointer only to a strictly older live verifier frame, preserving its actual
state; an address of the exiting frame remains forbidden."


Job 143 built 5ee00a445. Thirteen expected verdicts matched; the direct and
nested live-ancestor positives reached their returns correctly but then
failed reading a caller slot marked STACK_POISON by dead-code elimination.
The callee-owned negative was rejected at return as required. Full census
did not start. Raw: `raw/verified-controls-20261109T084215Z/`.

The static stack-liveness transfer discarded an unannotated BPF call's R0
frame relationship. It therefore saw the caller's later indirect read as
unrelated to the stack, and erased its initialized slot before the call.
The reworked rule conservatively tracks a possible returned frame alias when
an actual tracked argument derives from a frame. It reuses ARG_IMPRECISE over
all currently live ancestor frames (the pinned MAX_CALL_FRAMES is eight), so
a later memory use keeps those slots rather than treating them as dead.
This hint grants no register type or initialized byte: the ordinary forward
verifier still proves the actual callee instructions, return lifetime, stores,
reference handling and native clobbers. Uninitialized and poisoned bytes are
not resurrected, and actual callee-owned return pointers still reject. More
state may remain live and reduce pruning; the full census must measure that
cost and any resulting regressions. The same fifteen focused controls remain
unchanged, including the two previously failing real post-return loads.


## Job 151: controls pass, result rule has zero isolated entry gain

Parent 6dc4f10c23, kernel 28366cb6f, 2026-11-09 10:30:35Z--10:43:26Z.
All fifteen focused KVM obligations pass, including direct/nested ancestor
loads and rejection of the exiting frame's address. The whole census admits
5,548 entries / 6,270 bodies over 21,217 entries / 74,595 weighted bodies.
Rejected: 15,546 / 67,488; incomplete: 123 / 837; load infrastructure: zero.
`return-liveness.csv` retains every ranked class.

The +64 entries / +82 bodies relative to job 133 must not accept this rule:
62 were prior load-infrastructure failures and two were the callback-address
failures. Shared preparation/source bindings changed while this job waited;
all old 63 binding-related losses are now restored. Seventy private entry
spellings changed, with seventy replacement spellings. The raw object/program
comparison therefore lists 22 prior accepted labels as absent. On unchanged
function spellings there is no lost accepted entry, but renamed entries are
not silently paired by stripping numeric suffixes. This is a changed-input
observation, not a 64-entry causal verifier gain.

The three concrete ancestor-return candidates pass their former barrier but
remain refused: two next lack a nonnull output-buffer fact and the third
reaches a later memory-store barrier. There is zero independently attributable
new admission for the current ancestor/result rule. The next experiment must
rework result provenance rather than claim acceptance from the binding gains.
Raw: `raw/verified-census-20261109T103304Z/` and
`raw/steps-verified-return-liveness/`. The queued job requested no units target.

The new table has 118 marker-free entries / 467 bodies whose scalar-pointer
failure follows a global-summary call. This is a candidate diagnostic set,
not a claim that all results are pointers or all will pass. A pointer-shaped
BTF result may select actual body verification; only the real returned
register state can prove an output capability. Native allocation or erased
void-pointer results remain unknown unless their actual body is available
and establishes the fact. This extends the result experiment beyond three
caller-stack returns while preserving the existing safety obligations.


### Reworked result-provenance rule

A global BPF callee with a pointer-shaped logical result selects existing
caller-context body verification before argument-summary matching when its
old summary would otherwise forget the pointer result. Calls already carrying
result-argument, null-result or readonly-result state keep their prior path. This is
only a choice of proof path: an actual scalar or nullable result stays scalar
or nullable, and all body accesses, native effects, output state, references,
locks/sleep restrictions, recursion and stack bounds remain checked. Existing
native scalar-result handling keeps its native-only guard; a shared BTF
result accessor supplies no register state. Actual live-ancestor results use
the already tested frame-lifetime and liveness support.

Two controls add a real pointer-result function that selects one of two
initialized caller words using an ordinary time-helper scalar, with no
pointer-bearing spill argument (must verify), and a pointer-shaped function
whose actual bytecode returns scalar address bits 1..8 (the caller's
dereference must reject as scalar). Both retain a real BPF call and returned
register use; the time-helper value prevents constant/returned-argument
optimization from removing the call or forwarding its result. The earlier fifteen
controls remain. This reworks the zero-gain stack-result experiment into a
generic actual-result proof; acceptance still requires whole-corpus gain on
the current prepared population, not gains from restored Native bindings.


## Job 155: actual-result extension also has zero entry gain

Parent a3a59cd333, kernel f593621d1, 2026-11-09 10:54:10Z--11:19:16Z.
All seventeen KVM control verdicts pass. The complete accepted set is exactly
the previous set: 5,548 entries / 6,270 bodies, gain zero, regressions zero.
There are 15,547 rejected entries / 67,489 bodies, 122 incomplete / 836,
zero infrastructure failures, total 21,217 / 74,595. `actual-results.csv`
retains the full first-error table. Raw: `raw/verified-census-20261109T110855Z/`
and `raw/steps-verified-actual-result/`.

The real caller-context return facts were recovered, but other barriers still
prevent every candidate admission. This fails the whole-image gain criterion;
the result/ancestor-return/liveness experiment is not accepted. Replace its
experimental paths and controls in a forward commit rather than accumulating
zero-gain relaxations. Existing admitted argument-context and address-mask
rules stay. Returned buffers need independently proven nullability/extent,
and unavailable native allocation results need a real provenance contract;
a formal pointer result cannot supply either guarantee.

Comparison with the early broad stack-context run identifies two old actual
admissions now blocked in memory bounds, both at the same generic operation:
an eight-byte copy crosses adjacent four-byte scalar members. The current
whole table has 30 marker-free first failures / 48 bodies at member-end
boundaries. These are candidate failures, not a forecast of thirty admissions.
The next proof may classify a read as scalar only when BTF covers every byte
with adjacent integer members inside the same struct, with no pointer, union,
bitfield or padding. The outer object bounds and special-field exclusions
remain; stores retain the old member/write-authority path. This uses actual
BTF storage facts and cannot create a pointer or a value range from the copy.


### Replace the unproductive result experiment with scalar BTF read spans

The forward replacement removes the pointer-result body-selection extension,
ancestor-stack-return relaxation and associated imprecise result-liveness
fallback. They produced zero entry gain in two whole-corpus runs. The admitted
argument-context and address-mask mechanisms stay. The five extra result
controls are replaced by two controls for the next measured class; their raw
historical evidence remains available and their source remains in git history.

For a read spanning multiple members, the ordinary BTF access path may return
SCALAR_VALUE when every accessed byte is covered by adjacent non-bitfield
integer fields inside one struct. Pointer storage, holes, unions and writes
continue through the prior path. Existing allocated special-field exclusions
run first. This grants neither a pointer capability nor a stored integer
value/range; it recovers only the physical scalar storage span from BTF.

The two new controls obtain a real current-task pointer from the stock
get_current_task_btf helper (ID 158 in this pinned UAPI). CO-RE supplies the
actual native field offsets. A single eight-byte read over adjacent __state
and saved_state integer fields must pass. A read starting at saved_state and
crossing into stack-pointer storage must reject. No entry parameter or custom
annotation creates a memory capability. Both are load-only in the same
production loader, and the earlier twelve controls remain. Whole-image gain
is pending; the current candidate class contains 30 marker-free entries /
48 bodies, not thirty promised admissions.


## Scalar BTF read spans accepted: job 158

Parent 4e75491343, kernel 2b7ab0fdd, 2026-11-09 11:31:22Z--11:56:18Z.
All fourteen focused KVM verdicts pass in 3.33 seconds. The full census
verifies 5,555 entry programs / 6,281 bodies: +7 entries / +11 bodies over
job 155, with no accepted-set regressions. All 21,217 exact object/program
keys, function spellings and individual body weights match that comparison.
There are 15,546 rejected entries / 67,602 bodies, 116 incomplete / 712,
and zero load-infrastructure failures; total 21,217 / 74,595.
`scalar-spans.csv` retains the full ranked failure table.

The seven new entries are kvasprintf, devm_kvasprintf, __dev_probe_failed,
minmax_subwin_update, minmax_running_min, minmax_running_max and hvc_set_winsz.
Every former first error is an eight-byte read crossing adjacent integer
fields (__va_list_tag, minmax_sample or winsize). All gains are marker-free.
This names evidence rows, not a rule keyed to functions. The unproductive
result/ancestor/liveness paths were replaced rather than accepted; these
seven admissions supply whole-image acceptance of the scalar-span rule.

Current net relative to the fresh 5,348 / 5,833 census is +207 / +448,
including the previously reported shared-input/binding recoveries; only
the immediate +7 / +11 is this rule's matched-cohort effect. Historical
job-105 binding losses were restored by job 151 as already recorded.
Raw: `raw/verified-census-20261109T114608Z/` and
`raw/steps-verified-scalar-spans/`. No units target was requested.

Coordinator sentence: "A read spanning adjacent integer BTF members may
produce an unconstrained scalar when BTF covers every byte within one
struct, excluding padding, bitfields, unions, pointer and managed storage;
this grants no pointer capability or integer value-range fact."

The largest pointer class still contains 5,064 marker-free entries / 9,002
bodies. Ordinary list traversal compares a nullable next link unequal to
a nonnull sentinel; that inequality does not prove the link nonnull.
Native out-parameters, erased void fields, and borrowed allocation results
need source/bytecode provenance and lifetime contracts. Granting them from
a formal type would waive the required guarantee, so those subcases stay
refused. The next recoverable offset class includes bounded reads within
fixed BTF arrays; the current constant-offset path forgets the common
element layout even when every possible index is within that same array.


### Fixed-array read projection candidate

The next generic rule recovers a common element layout for a bounded variable
BTF read. It applies to a fixed array member of the actual root struct, with
a power-of-two element size and tnum-known low bits. The actual bytecode's
minimum and maximum must keep the entire access inside the same array and
the fixed within-element access inside one element. Only then does the
existing BTF walk inspect the corresponding first-element offset. The real
load instruction and source register are unchanged. This does not enumerate
indices, impose a new verifier budget or create any rejection path. Other
reads and every write retain their old behavior. Allocated special objects
retain their old access path.

All ordinary pointer-field typing, nullability, read-only/address-space/RCU
flags and untrusted probe handling remain downstream. Dynamic scalar reads
receive no field value-range refinement from the representative element;
the range hook receives the original variable source and original access
offset. BTF supplies a repeated physical element layout, while the existing
helper/actual register supplies the object's capability. A formal parameter
type or unchecked native result supplies neither.

Three new controls use the actual get_current_task_btf helper and CO-RE
location of the fixed task pid_links array. A time-helper-derived index
masked to the actual four elements reads a pointer field and must verify.
A wider index escaping the array must reject at the offset proof. A valid
index followed by dereferencing the nullable element field without a NULL
test must reject as nullable. Their actual compiler output retains both
helper calls, the variable shift/add and pointer-field loads. The existing
fourteen obligations remain, in the same focused guest test. Host tests:
12 passed, one guest test deselected. Whole-image gain is pending.

The current marker-free offset class has 218 entries / 467 bodies; many
represent unknown dynamic extents and will remain refused. This rule claims
no predicted admission count and cannot assume an array extent beyond BTF.

Coordinator sentence if accepted: "A bounded variable read within one fixed
BTF array may use the common element layout when bytecode proves a fixed
within-element offset; ordinary loaded-value, nullability, address-space,
lifetime and probe rules remain unchanged."


## Fixed-array read projection accepted: job 160

Parent 0d875273d4, kernel 66d9949a4, 2026-11-09 12:31:53Z--12:42:25Z.
All seventeen KVM obligations pass in 3.28 seconds. Full census: 5,564
verified entries / 6,314 bodies, +9 / +33 over job 158, regressions zero.
All 21,217 exact entry keys, function spellings and individual body weights
match. Rejected: 15,532 / 67,562; incomplete: 121 / 719; infrastructure: zero.
Total: 21,217 / 74,595. `array-elements.csv` retains the ranked class table.

Eight new entries are PCI resource-region readers and one is xas_pause;
every prior first error is a bounded variable BTF array read. All are
marker-free. These are evidence identities, not function-specific rules.
The negative controls reject an index outside the declared array and an
unconditional dereference of a nullable loaded element, respectively.
The rule is accepted by whole-image gain. Current net over the fresh
5,348 / 5,833 census is +216 / +481, including the previously disclosed
shared-input/binding recoveries. This immediate +9 / +33 is a matched-cohort
comparison. Baseline-manifest verified count is now 5,564 because another
shared export refreshed it; the comparison above uses the retained census.

Raw: `raw/verified-census-20261109T123224Z/` and
`raw/steps-verified-array-elements/`. No units target was requested.
Coordinator sentence: "A bounded variable read within one fixed BTF array
may use the common element layout when bytecode proves a fixed within-element
offset; ordinary loaded-value, nullability, address-space, lifetime and
probe rules remain unchanged."


### Logical address-bit shift precision candidate

The current first-failure table has 20 marker-free entries / 65 bodies
failing an immediate logical right shift of a pointer-valued register. This
is integer bit extraction, like the admitted immediate mask. On the existing
privileged address-disclosure path, the new transfer discards every pointer
fact and applies the normal scalar RSH transfer to unknown address bits.
ALU32 uses its actual low-word operation and zero extension; ALU64 uses the
full-word shift. The resulting numeric bound comes only from bytecode and
grants no object identity, dereference, lifetime, initialization or write
capability. Unprivileged policy, pointer tagging with negative masks,
left/arithmetic shifts and non-immediate shifts remain unchanged.

Four controls add ALU64 pointer bits shifted right by 61 and ALU32 low bits
shifted right by 29. Each must index an initialized eight-byte caller stack
array using its proven scalar range; attempting to dereference the extracted
integer itself must reject as scalar. A volatile base retains actual ADD
instead of LLVM's unrelated pointer OR idiom. The earlier seventeen control
verdicts remain. The small kernel change extends the existing bit-extraction
rule rather than adding a function, name list or formal-type capability.
Whole-image admission gain is pending, with job 160 as the comparison.

Coordinator sentence if accepted: "Under the existing privileged address
disclosure policy, immediate logical right shifts may discard pointer state
and use ordinary scalar bit/range transfer, including ALU32 zero extension;
the extracted integer has no memory capability."

The C low-word shift is optimized by LLVM into ALU64 RSH plus AND, so
the two ALU32 controls retain one explicit ordinary BPF `w1 >>= 29`
instruction with an accurately tied register operand. Assembly inspection
confirms the real pointer spill/reload precedes that instruction, with no
intervening cast to scalar and no native-sequence section. This fixture
constructs standard BPF bytecode; no native bytes are admitted. All four
new control instruction sequences were inspected before queue submission.


## Job 168: logical shifts yield zero entry gain; retire the candidate

Minimal-system configuration, parent 093f072af4, kernel df6f45e48,
2026-11-09 12:48:47Z--13:01:31Z. All twenty-one focused KVM verdicts pass
in 3.41 seconds. Full accepted set exactly equals job 160: 5,564 entries /
6,314 bodies, gain zero and regressions zero. `address-shifts.csv` retains
the ranked table. The scalar bit facts are recovered, but other barriers
block each candidate; the shift extension fails whole-image acceptance. Rejected: 15,533 entries /
67,564 bodies; incomplete: 120 / 717; infrastructure: zero; total:
21,217 / 74,595.
A forward replacement removes only that unproductive extension and its four
controls. The admitted immediate mask, caller-context, spill-history, BTF
scalar-span and fixed-array rules stay. No history is reverted or rewritten.
Raw: `raw/verified-census-20261109T125120Z/` and
`raw/steps-verified-address-shifts/`. No units target was requested.

### Paper target functions and configuration transition

`address-shifts-targets.csv` contains all 25 exact target names from the
"Target functions" section of `docs/paper/experiments.md`, including four
absent from this minimal prepared corpus: ext4_file_read_iter,
unix_stream_sendmsg, tcp_sendmsg and tcp_recvmsg. Of the 21 present entries,
vfs_getattr is verified and twenty are rejected; the retained export tiers
are one verified and twenty trusted. Absent entries have unobserved tiers,
not a fabricated native/trusted verdict. The export manifest observed at
2026-11-09T12:29:46.855418+00:00 is identified in the raw report separately from
the fresh normal-load verdict. Native-sequence markers remain explicit.

Every future census now generates target-functions.csv automatically from
that owning paper section, with exact function identities, fresh census
status, tier/source, retained export tier, marker, body count and first
refusal. The list is reporting priority only and supplies no verification
rule or annotation. Digit-bearing names such as ext4_file_read_iter are
preserved. The census also retains the actual kernel.config so configuration
changes cannot be hidden behind a mutable tree path. The existing host CLI
test covers accepted, rejected, absent and Native-export-only target rows.

Target-driven inspection first favors pointer facts, but the concrete first
failures require guarantees the verifier cannot invent: rw_verify_area
loads a nullable file_operations field without testing it;
generic_file_read_iter dereferences an entry argument currently nullable;
futex_wake dereferences a nullable unavailable Native result; vfs_statx's
global path interface has erased pointer fields into byte memory. The
majority of other target objects also contain native sequences, requiring
compiler KOperations independently of their current first refusal.
vfs_fstatat requires a correctly modeled sleepable entry/call context.
These need compiler/caller/native-effect contracts; accepting by type,
ignoring native effects or suppressing sleep/null rules would waive a
guarantee. The next class choice will use the fresh isolation target table.

Coordinator moved the shared tree to the isolation configuration with cgroups,
page-table views, ext4 and loop; job 172 builds it. Every subsequent VERIFIED
tree job uses RUNG=04-isolation. The next census is a fresh isolation baseline
after job 172, with no minimal-census regression or gain subtraction across
different configurations. The final minimal result above is retained.


## Isolation baseline: job 178 and target-first scope

Job 172 completed the isolation configuration; job 178 then ran with parent
8b4b7695a1 / kernel 882409f43, 2026-11-09 16:23:39Z--16:39:43Z. All seventeen
KVM controls pass in 3.45 seconds. The primary target count is now 2/25:
vfs_getattr and tcp_sendmsg. All 25 targets are present in this configuration.
This is a new population, not a causal verifier gain over the minimal system.
`isolation-targets.csv` retains every target tier and first refusal.

The whole-corpus entry count is 7,036 verified / 28,592 total (24.61%).
Separately, 7,882 / 100,466 body instances include private subprogram copies.
Rejected: 21,376 entries / 91,339 body instances; incomplete: 180 / 1,245;
infrastructure: zero. `isolation-baseline.csv` retains the full ranked table.
No previous-census regression subtraction is made across configurations; the
current retained manifest has no verified-entry regressions on this baseline.
Raw: `raw/verified-census-20261109T162722Z/`, including its actual kernel.config.

The coordinator's free audit finding 2 changes prioritization to the 25
targets and explicitly requests one queued origin-classification job before
choosing the nullable-pointer rule. The shared diagnostic parser now records
observed entry arguments, field loads and call results through register moves
and full stack spills, with function ownership and source/instruction
evidence. Missing definitions stay unknown. These are diagnostic observations,
not proofs, not source invariants and not verification relaxations. The same
job reports retained exported AOT executable code bytes separately for entry
bodies and all bodies including private copies, with verified bytes and any
unavailable exported objects explicit.

Option B is read in full: its guarantee is memory safety conditional on
source invariants transported by inferred stock annotations. A source's
unchecked dereference is not an unconditional runtime proof of nonnullness,
trust or native effects. The classification selects the provenance channel
and required condition before a generic rule is chosen. No formal parameter
type supplies a new capability and no safety rule is deleted.

The requested additional private-prototype census remains a diagnostic
comparison to implement after this classification: any own-body pass under
external prototype assumptions is separate from complete-program verification
and cannot increment the primary verified-target count or accepted set.
It must retain exact per-copy BTF identities rather than pairing specialized
private copies by function name. No native-sequence bytes enter the verified
tier in either arm. All further shared-tree jobs remain on RUNG=04-isolation.


## Job 220: nullable origins and code-byte denominators

2026-11-09 21:15:39Z--21:16:12Z, parent 73c51a51c4, no new loads or
verifier change. Primary count remains 2/25 target functions. Entry count:
7,036 / 28,592. Body instances: 7,882 / 100,466, including private copies.
Retained exported x86 executable code sections: verified entry bodies
806,132 / 9,704,923 bytes; including all private copies, verified
1,028,946 / 40,663,340 bytes. No exported objects were missing. These are
retained AOT ELF section bytes, not freshly exported JIT objects or BPF
bytecode bytes. `nullable-origin-counts.json` preserves the source paths
and full receipt. `nullable-origins.csv` preserves every target observation.

Of 5,531 first nullable-pointer failures across the isolation census, the
observed origins are 3,243 field loads, 1,864 validation-entry arguments,
392 call results, 31 unknown and one tracked stack address. The last
anomalous class remains separate for manual inspection, not silently
reassigned. Target origins are ten field loads, one entry argument and one
Native call result. Thus the next source-invariant candidate is the field
channel; merely changing formal-entry defaults would miss ten targets and
would invent capabilities the current entry contract does not supply.

Any option-B candidate must carry its inferred source condition explicitly:
memory safety is conditional on that invariant, while object layout,
address-space/lifetime flags, native effects and all other checks remain.
The current field-write table distinguishes candidate_nonnull evidence from
effective_nullable and expressly leaves missing field facts nullable. It
cannot be promoted merely by reading the candidate column. The next
investigation must identify actual transported stock annotations and their
source meaning before changing the loaded value's nullability.

For the requested copy comparison, use each private member's exact local
BTF type ID and prototype, without changing its instructions or replacing
its body. Independent global-prototype verification still checks callees
after the entry. A later independent callee rejection proves the entry's
conditional body check passed; a caller-context fallback is reported as
not fully isolated. The comparison will be diagnostic-only, with no
accepted-set or verified-target promotion and no trusted retry or export.


### Private-prototype diagnostic implementation

The existing verification-only loader has an explicit private-prototypes
comparison arm. Before BTF load, local static FUNC records become GLOBAL
using their original local type IDs and their unchanged prototypes. Root
records are excluded using the object's own libbpf entry metadata; an
observed root type that changed or was subsequently cloned is marked
incomplete for own-body interpretation. No native-name provider selection,
function-name pairing across programs or instruction replacement occurs.
The same normal BPF_PROG_LOAD still verifies the entry and every called
global body. Existing caller-context fallbacks, bounds, native effects,
references, sleep/context and native-sequence rules remain. No kernel
change or new admission check is introduced.

This arm implies verification-only and emits prototype_pass rather than
verified. It has no trusted retry, JIT object export, link or execution.
The joiner writes an empty accepted.json and a diagnostic receipt with
accepted_set_published=false; it never adds to verified targets or entries.
A rejection during independent func#N validation, N>0, establishes that
the entry already passed conditionally on prototype calls: the pinned
verifier invokes do_check_main first and only on success do_check_subprogs.
An entry failure with caller-context fallback stays not_isolated; prototype
or callback metadata failures and truncated/unavailable evidence stay
incomplete. Successful loads prove the entry too, while erased successful
trace counts remain unknown.

The comparison uses the retained normal census by exact object/program key.
It reports missing and new keys separately and records normal rejected
entries whose own body conditionally passes. These are conditional diagnostic
results, not a causal claim that every such normal failure came solely from
a private copy; metadata/prototype incompatibility and changed proof state
remain visible. Optimized private interfaces and static-only callback rules
can limit this arm.

Three additional controls retain real static private calls: an entry passes
its byte-memory prototype while the private body rejects an out-of-bounds
read; a safe private body passes; a root's independent scalar dereference
rejects. The first must be reported as entry conditionally passed/copy
rejected, the third as own-body rejected. The original seventeen control
obligations run in the normal arm first; all twenty then run in the diagnostic
arm before its complete census. Source instructions and live execution are
unchanged. KVM and whole-corpus results are pending.

Coordinator sentence for the source-invariant boundary: "Under option B,
a nonnull/trust condition inferred from an unchecked source dereference
must identify that source use and path; it is not an unconditional global
nonnull promise for every load of the same field. Bounds, address-space,
lifetime and native-effect obligations remain independent."

Host verification on the final diagnostic implementation: 12 tests pass
(7.56 s), one guest test deselected. The same tests now assert the target
denominator, private-copy body note, exported-byte availability, own-body
classification and permanently empty diagnostic accepted set. The shared
normal census receipt now includes those target/body/code-byte units too,
reusing the byte reader introduced for job 220. Assembly inspection of all
three new controls confirms a real call to a local static private_word and
ordinary BPF helper/memory instructions, with no native-sequence section.


Job 223 compiled the exporter and passed all seventeen normal KVM controls
(3.61 s) on 2026-11-10 01:44:14Z--01:45:02Z. The separate prototype-control
script then failed at import: ModuleNotFoundError: tools. No prototype load
or full diagnostic census ran. The make entry now supplies the same current
repository PYTHONPATH as the existing normal control target. This repairs
the actual launcher fault without changing any control verdict obligation.


Job 229 reached all twenty real prototype-load controls. Seventeen legacy
verdicts and the root-scalar negative matched; the nominally safe private
body failed because its independent BTF byte-memory prototype is nullable.
The unsafe private control likewise stopped first on that nullable parameter.
This is a fixture/prototype mismatch, not a kernel rule outcome. The private
fixture now explicitly returns for NULL and its caller supplies a genuine
helper-selected NULL/stack alternative, preventing LLVM from deleting the
private NULL branch from its sole known nonnull call. Assembly confirms that
branch remains. The out-of-bounds private negative still must reject and the
root-scalar negative remains unchanged. Full diagnostic census is pending.
Raw: `raw/verified-prototype-controls-20261110T020737Z/`.


## Implement option B from unchecked source accesses

The coordinator explicitly clarified that source-derived preconditions are
authorized by the operator's 2026-10-25 option B; the prohibition concerns
capabilities invented from formal types alone. The production compiler now
inspects real memory instructions with source locations at final BPF code
emission. Stack/global object addresses need no assumption. Actual dominating
source NULL branches are recognized using the existing source branch proof,
not LLVM nonnull/dereferenceable attributes. Exact source argument bases with
unchecked uses select the existing stock arg:nonnull emitter; incompatible
explicit roles remain authoritative. No LLVM optimizer nonnull attribute or
executable instruction is added.

The field/call-result channel needs a use condition rather than a global
field promise. A compiler-generated BTF DECL_TAG groups unchecked memory-use
coordinates by their exact source filename. The filename/line/column encoding
was checked against this tree's LLVM BTFDebug::populateFileContent and
constructLineInfo implementation. CO-RE passthrough addresses are traced to
their actual source pointer, so an explicit field NULL guard is recognized.
Only this final codegen file changes; earlier lowering plugins and extraction
remain unchanged. Existing debug-tag emission/rebasing transports the record.

At a matching source coordinate, the normal verifier may refine an already
BTF-typed ordinary kernel object pointer to trusted/non-NULL under that
source invariant. Scalars are never reinterpreted as pointers. User/per-CPU,
RCU and allocated/non-owning managed lifetime states retain their prior
paths. Offsets, object extents, initialization, read-only state, references,
Native clobbers/calls, recursion and all other existing checks stay. This is
a positive state refinement, with no new rejection check, kernel data-layout
change, runtime call or runtime check. Native-sequence admission is unchanged.

The guarantee is explicitly CONDITIONAL: each reached annotated unchecked
source use requires its existing typed pointer to be non-NULL and live under
Linux's own invariant. This does not prove that invariant, native effects
or synchronization. It does not claim unconditional memory safety. The
normal census/target reports mark source-invariant metadata presence; that
conservative flag is not a count of visited or used assumptions.

Five controls use the actual production bpf-codegen, not manually written
contracts: an unchecked typed task->fs->users read must pass; an identical
unannotated control must still reject; a read beyond the object and a
scalar-address dereference must reject; a source NULL-guarded read must pass
without an unchecked-use tag on the guarded read. Controls inspect the
produced BTF for source-use and arg:nonnull output. The original seventeen
normal controls and the three repaired private-prototype controls remain.
KVM/compiler/full-census acceptance is pending.

The source-invariant job will rebuild compiler tools, run focused controls,
then ask the existing units make edges to re-emit changed final codegen
outputs. It does not invoke extraction or earlier Source lowering, capture
features, link or boot. Re-emission is required because the authorized change
is in compiler-produced metadata, not a verifier-only edit. All work remains
in the existing isolation tree under its normal queue/lock.

Coordinator sentence: "Option B's nonnull/trust facts are inferred from
unchecked source accesses and carried by stock argument annotations and
source-use BTF metadata; memory safety is conditional on those Linux source
invariants, while scalar identity, bounds, address-space and managed-lifetime
checks remain independent."

The refinement is confined to actual BPF LDX/ST/STX memory instructions.
Helper/Native-call argument checks cannot acquire a capability from a nearby
source coordinate. Root scalars, pointer casts from integers and unannotated
programs retain the previous behavior. Final-emission source inference
reuses the existing source NULL-branch analysis and the existing stock
argument-tag emitter. The common earlier-pass header is unchanged, avoiding
a rebuild of the lowering plugin merely to emit metadata at the last stage.

Focused host verification on the final source-invariant changes: 12 passed,
one guest test deselected. Actual backend compilation, generated BTF checks,
25 load-only KVM controls, final-emission re-use and both complete census
arms are queued acceptance work; they are not claimed passed here. No
positive target-entry gain is claimed before that complete result.

## Isolation configuration: complete retained-object loop, 2026-11-12

Question: can the current verifier retry every retained object without
compiling the kernel corpus again? CORE job 470 ran the existing
`verified-census` target in the single isolation tree
`/workspaces/store/trees/edit-loop-native`. Its Native Kbuild reported no
vmlinux work; the exporter was rebuilt, and eleven parallel guest workers
ran normal verification over the retained prepared objects. Source lowering,
trusted retries, JIT-object export, AOT linking and workload boots were outside
this census. The queue receipt records 05:33:24.754–05:49:38.705 UTC.

| Retained objects attempted | Normal verifier accepts | Queue wall time |
|---:|---:|---:|
| 29,422 | 9,671 | 973.951 s |

Raw acceptance and diagnostics:
`/workspaces/store/trees/edit-loop-native/raw/verified-census-20261112T053350Z/`.
Queue timing:
`/workspaces/store/queue/job-470/trials/1794461604198741431/receipt.json`.
The wall time includes the incremental Native check and exporter build;
it is not an isolated verifier CPU-time measurement. All prior accepted
entries remained accepted. This confirms the complete census path; it
establishes no verified-count gain and does not replace the measured running
image's 9,671 of 29,417 definitions.

The earlier definition refusal report omitted `stages/aot-boot.csv`, the
first page containing 3,170 trusted definitions, while reading its numbered
pages. Reading all pages of one latest image report restores the denominator
to 19,746 trusted definitions. The 16,576 total in the earlier published
table is incomplete. The corrected final-diagnostic table and the retained
scalar-global type repair are queued focused acceptance work.

The follow-up focused controls passed in job 486 (three tests, 20.96 s)
and job 487 (four tests, 13.33 s). These are host compiler/reader controls,
not new kernel admissions. Job 486's re-extraction classified all 19,746
trusted definitions in 44 s; the corrected table is published with the
isolation measurement. Job 471's 4,151 s table read had destroyed quoted
CSV newlines and is superseded, with its raw output retained.

Job 487 traced scalar as well as nullable pointer refusals from the complete
normal census, using its independent batch records in parallel (16 s).
Observed origins for 6,773 register-named pointer refusals are:

| Observed producer | Rejected entry attempts |
|---|---:|
| Field load | 3,620 |
| Call result | 927 |
| Entry argument | 858 |
| Arithmetic or unrecognized producer | 702 |
| Immediate bits | 659 |
| Stack address | 7 |

These are entry-attempt diagnostics, not final-definition coverage or
predicted admissions. Only 27 immediate producers are zero. Many nonzero
immediates identify native data objects whose image BTF omits their VAR;
examples include `pause_on_oops_flag`, `keep_bootcon` and
`cgroup_no_v1_mask`. Their lowering logs say `missing or ambiguous image
VAR` before the scalar relocation. Extending the existing native-storage
BTF completion is the next general mechanism to investigate.

`memory_open` is a distinct precision case. Its retained object already
describes `random_fops` as a pointer to the 272-byte `file_operations`.
The full normal-verifier trace rejects instruction 54 on a path where R4
is exactly zero: a preceding constant-mask membership test failed to
refine the switch index, so verification explores an impossible null arm.
The retained-scalar metadata repair therefore has no established gain for
this function. No scalar was cast into a pointer capability, and no
KOperation proof or new runtime check was added.

Raw producer observations:
`/workspaces/store/trees/edit-loop-native/raw/verified-origins-20261112T072509Z/`.
The pre-rebuild special-instruction comparison completed in 23 s and is
retained at `raw/verified-body-baseline-20261112T0559Z` in the same tree.
It records existing Native/AOT differences, including trap/padding and
barrier instructions; it is a baseline, not proof of equal instructions.

## Isolation global-address replay and assembly inventory, 2026-11-12

Question: does completing the Native global-storage metadata increase ordinary
verification of every retained entry, and which source assembly forms occur in
the trusted native-sequence cohort?

The sole Native source used by job 533 was kernel `74dc902d158393a491c5869c8312896702a7e8e4`;
the parent subsequently pins `82040911a429f2969a397ac70fa3ede69093c8d5`, which this
run did not test. Native BTF completion recovered the previously absent storage
for `pause_on_oops_flag` and `keep_bootcon`. Incremental retained lowering ran
before this replay. The parallel preparation admitted eight workers for a request
of ten, reserving 12 GiB and budgeting 4.5 GiB per census unit. The normal verifier
ran in ten concurrent guest batches, without trusted retries.

| Job 533 outcome | Entry programs |
|---|---:|
| Ordinary verifier accepted | 8,330 |
| Rejected with a diagnostic | 20,894 |
| Incomplete diagnostic | 198 |
| Total attempted | 29,422 |
| Newly accepted against the preceding full census | 77 |
| Previously accepted, now rejected | 1,418 |

Of the 77 gains, 76 join to the old immediate-producer cohort and one lacked a
prior register-origin observation. The entire immediate subclass contained only
659 of 6,773 observed register refusals (9.7%); its maximum possible contribution
is therefore about 659 entries before other barriers. This mechanism is not a
solution for the much larger field-load subclass.

All 1,418 regressions are pointer-provenance refusals. For example, the current
lowering loses persistent allocation bindings for `__tracepoint_tlb_flush` and
`__supported_pte_mask` even though their VAR records remain. The storage completer
had an all-or-nothing retained-DATASEC path: one mismatching entry discarded every
retained allocation in its section. A generic relaxation now retains independently
resolved neighboring entries; its existing real compiler fixture passes in job
538, including one stale extent beside valid objects. Whole-corpus recovery remains
to be demonstrated; the 77 gains do not establish a net improvement.

The replay target took 2,151 s, including preparation and pool refresh; the complete
job ran from 12:40:31 to 13:16:55 UTC (2,184 s). The ordinary guest portion began at
13:01:24 UTC. Corrected one-second process-tree sampling recorded a 37.678 GiB RSS
sum peak and a 6.908 GiB minimum host availability. Shared pages count separately
for each process; host availability includes CORE's concurrent compiler probes,
which were stopped after breaching the required reserve. This is sampled RSS,
not a cgroup memory high-water measurement. All samples remain in
`raw/steps-verified-thread-memory-20261112/memory.csv` and its final JSONL summary.
The previous preparation attempts were interrupted and are not folded into an
uninterrupted fast-loop timing.

The current booted-image measurement remains **9,670 / 29,417 running definitions**.
Job 533 is an entry-verification replay, not a linked-image boot measurement.
The earlier production export remains partial and must not be used as a complete
image. Full raw census: `raw/verified-census-20261112T130124Z`.

Job 534 completed the existing assembly differential controls and parallel
LLVM MC inventory. The published [assembly table](assembly-templates/analysis.md)
and paginated CSVs retain exact templates, constraints, opcodes and memberships:
11,275 measured trusted definitions contain native-sequence markers, 336 template
groups overlap, and 2,588 combined signatures partition all 11,275 definitions.
There are 934 definitions without a retained source form and 20 with an incomplete
decode. The final-unspec subset contains 7,712 definitions; it is distinct from
all marker-bearing definitions. The marker census is the prior full 09:04 replay,
joined to the measured trusted cohort, not the new 13:01 result. Original-source
assembly incidence does not prove a template caused the final rejection. The
4.7 MiB complete MC inventory stays raw at
`raw/verified-assembly-20261112T131659Z/inline-mc.json`. KOperation proofs remain
pending the operator's instruction and were not built.

## Field-load triage and hard job budgets, 2026-11-12 13:19–13:50 UTC

The 30-minute triage extends the existing origin tracer and C++ BTF reader.
It records the base register's observed verifier type, source-entry argument
provenance, load width and offset. It joins typed registers directly to BTF;
for an untyped `mem` register it reports the candidate original Native function
parameter type. That candidate is diagnostic evidence, not a verifier-established
nominal object identity. Missing layouts and unclosed identities stay unresolved.
The existing C++ model's `--field-summary` mode retains nominal pointers, fields,
qualifiers and real BTF IDs while avoiding recursive whole-kernel graph expansion.

Job 539 passed the existing real Clang BTF controls (3 s), traced all independent
census batches and grouped the fields (6 s), then completed the required pre-build
body comparison (23 s). The diagnostic job's sampled RSS sum peaked at 1.300 GiB.
Its body comparison has exactly the same 7,300 difference rows as the 10:19
baseline, including all row contents; the existing 4,804 differing functions
remain differences, not an equivalence proof. Raw diagnostic data and shallow
BTF model are at `raw/verified-fields-20261112T133331Z`.

Job 543 subsequently passed all six loop controls (25 s), the real BTF controls
(4 s), and the corrected field report (18 s). Its published membership rows retain
typedef and type-tag spellings and clear overwritten register observations;
47 rows gain their exact scalar alias names, while all counts and the largest
group remain unchanged. The current table comes from
`raw/verified-fields-20261112T145539Z`; both raw versions remain retained.

The [field table](field-loads/field-type-groups.csv) partitions all **3,620 distinct
definitions**, with both paginated membership CSVs retained beside it. Base classes
include 2,358 `mem`, 226 `rdonly_untrusted_mem`, and 66 `rdonly_mem`. There are 2,320
pointer-typed field matches and 963 unresolved field types; the remainder have
known scalar/aggregate descriptions. The largest groups are:

| Observed base | Candidate BTF object | Loaded field type | Definitions |
|---|---|---|---:|
| mem | trace_iterator | trace_entry pointer | 394 |
| mem | unresolved | unresolved | 380 |
| rdonly_untrusted_mem | unresolved | unresolved | 226 |
| mem | super_block | void pointer | 85 |
| mem | file | void pointer | 78 |
| mem | inode | super_block pointer | 73 |
| rdonly_mem | unresolved | unresolved | 66 |
| mem | seq_file | void pointer | 62 |
| mem | file | inode pointer | 52 |
| mem | dentry | inode pointer | 42 |

All 394 entries in the largest group load `trace_iterator.ent` at byte 16,512.
The retained global-entry descriptor is `arg:nonnull`, giving `mem(sz=16568)`;
ordinary memory loads become scalar in `check_mem_access`. The source lowering
already records the BTF field and pointee in `ebpfos.btf.access` and
`ebpfos.btf.pointee`, but the nominal argument inference closes a whole use walk
before publishing the existing typed-object contract. Calls and source casts can
leave that walk open, and the parameter remains byte memory. The next generic
repair must preserve the incoming record/field fact through this existing path,
while retaining the old caller ABI and adding no rejection or runtime check.

There is also a second observed source-layout obligation: the example's field
has nominal type `trace_entry`, which is 8 bytes, while the source casts its address
to an enclosing event record and next reads at byte 8. Thus merely restoring the
nominal pointer cannot establish all 394 admissions. This is a source/IR/BTF
observation, not an executed post-fix verifier result. Its enclosing-record fact
must be handled generically; no arbitrary scalar-to-pointer conversion or global
bounds relaxation was implemented. The active all-retained global recovery replay
precedes activation of the next functional lowering change.

Job memory enforcement now records a declared `--memory-gib` in each new request
(defaults: heavy 40, KVM 12, light 4). The runner tries a per-job cgroup v2 with
`memory.max`, no swap, and group OOM killing. This container's memory controller
cannot be delegated beneath its populated cgroup (`EBUSY`), so the actual tested
fallback is inherited `RLIMIT_AS` plus aggregate process-tree RSS supervision.
Address-space limits apply separately to each process; the supervisor additionally
terminates the job's process group if their sampled RSS sum exceeds its budget.
`memory-limit.jsonl` records the mechanism, budget, peak and exit. This is host
OOM protection and adds no subject verifier or runtime check.

Job 538 passed two storage controls and all six loop controls, including a real
allocation failing with exit 73 under 128 MiB, two individually admissible children
exceeding their shared budget (exit 137), a succeeding neighboring process, and
an immediately succeeding next job. Its initial full recursive BTF report hit the
8 GiB address-space limit and failed alone with `std::bad_alloc`; the container
survived. The subsequent shallow job 539 succeeded within that same 8 GiB budget.
Thus per-job failure isolation is executed evidence, not a concurrency estimate.

## Pinned whole-entry replay, 2026-11-12 15:47 UTC

Job 546 built the sole Native base from the parent-pinned kernel
`82040911a429f2969a397ac70fa3ede69093c8d5` and reverified all 29,422 retained
entries. The result is **9,798 accepted**, 19,387 rejected and 237 incomplete.
Against the preceding complete 9,671 baseline this adds 128 and loses one,
for a net increase of 127 ordinary entry admissions. The remaining regression
is an allocation-description gap: one retained flexible record describes
1,216 logical bytes while its actual ELF object occupies 1,224 bytes. Its
lowering reports `no persistent allocation`; a generic flexible-allocation
repair remains necessary. No name-specific exception was introduced.

The normal replay target took 1,221 s; the preceding incremental Native/lowering
target took 1,337 s and controls 15 s, giving 2,573 s for the complete queued job.
Eight memory-budgeted guests stayed below the 40 GiB job limit: the queue guardian
sampled a 32.986 GiB process-tree RSS sum peak, and the independent one-second
pipeline sampler recorded 32.971 GiB with at least 24.208 GiB host memory available.
These are sampled RSS sums, with shared pages counted per process. Raw census:
`raw/verified-census-20261112T152714Z`; logs and memory samples:
`raw/steps-verified-pinned-budget-20261112`. The latest booted-image measurement
remains **9,670 / 29,417 running definitions**; this replay performs no AOT link
or workload boot and does not replace that measurement.

## Recorded per-unit compiler memory, 2026-11-12

Question: can ordinary units use all 16 CPUs on a 32 GiB VM with 27 GiB available,
while a whole specialization chain retains its larger individual cost?
The old 4.5 GiB constant admitted only three simultaneous units after the 12 GiB
host reserve. That constant is removed from the units make entry, census
preparation pools and proposal lowering. Existing per-job hard limits remain.

Each actual compiler command now records its kernel `wait4` peak RSS; long commands
also save live high-water samples so a killed job leaves a usable estimate.
Each persistent unit has a derived `memory.json` containing its latest stage
peaks, plus append-only, paginated `memory*.csv` evidence. A pool reads histories
in parallel. Its CPU ceiling uses the measured median for new units; when no
history exists yet, the documented bootstrap estimate is 512 MiB. It also accounts
for 64 MiB per unit's controller and 2 GiB per job's orchestration, retaining the
12 GiB host reserve. Each admitted unit reserves its own predicted peak, so a large
record does not set every other unit's price. A unit whose previous peak exceeds
the entire pool estimate runs alone and remains subject to the hard job limit.
Abandoned reservations are identified by the owning process's actual start ticks.
These are host scheduling facts, not verifier or runtime checks.

The queue also caps its effective limit at the memory available after the host
reserve and records both declared and effective budgets. Thus a declared 40 GiB
job on a VM with 27 GiB available receives an effective 15 GiB ceiling; an outlier
can fail that job before consuming the VM's remaining memory. Normal full-size
40 GiB jobs on the 61 GiB node retain their declared ceiling when headroom permits.

The focused controls execute real make children, compiler stages and allocations,
plus a retained-preparation routing check:

| Control | Observed result |
|---|---|
| 27 GiB available, 16 requested CPUs, ordinary 256 MiB histories plus one 40 GiB historical unit | 16 real concurrent make children |
| Two heavy and eight light units with a 512 MiB estimated pool | Total reserved cost stayed within 512 MiB; four light units overlapped |
| New unit | Used the historical median cost |
| Short 64 MiB allocation | Kernel peak retained even below the sampler interval |
| Long 48 MiB allocation | Peak persisted before the command completed |
| Abandoned reservation | Next unit proceeded and released its own claim |
| Changed compiler input with unchanged Native BTF | Existing retained-preparation target was scheduled, with the Source-unit table held unchanged |
| Existing incremental LLVM/make fixture | Equal bytes preserved products and timestamps; failures and resumes retained their previous outcomes |

Jobs 552, 556 and 557 passed these controls as they were extended; job 562 also
passed the preparation-routing control. Its total duration was 20 s and its sampled
process-tree RSS sum peak was 769.121 MiB, inside the declared 8 GiB limit.
All fixture builds borrow the one configuration's existing compiler tools.
The 27 GiB availability is an injected host budget on phobos-vt, while concurrency
and subprocess peaks are real measurements. The current will build was left
running; its next build picks up this policy, and its filesystem build wall time
will be measured then. No new pytest test function, compiler semantic change,
private kernel/build tree or source snapshot was added.

### Published normal admission after retained-package recovery, 2026-11-12

Question: does the complete retained corpus still admit after the provider-context
repair and the refreshed Native storage descriptions? Job 580 used the sole pinned
kernel `82040911a4`, the isolation configuration and all 29,422 retained entries.
Its Native/lowering step took 1,487 s; preparation plus normal KVM admission took
1,697 s. Every entry has a result. The provider-context crash that stopped jobs
566 and 572 no longer stops preparation.

| Result | Definitions |
|---|---:|
| Accepted by the normal verifier | 8,263 |
| Rejected | 20,871 |
| Incomplete preparation/verification | 194 |
| Load infrastructure failure | 94 |
| Total | 29,422 |

Against job 546's 9,798 accepted entries this is one gain and 1,536 losses, a net
loss of 1,535. Sampled losses fail with scalar memory access diagnostics; 1,028
first fail on R1 and 276 on R2. These are measured regressions, not admissions to
be carried forward from the old census. The remaining flexible-allocation example
also still rejects. Multiple intervening compiler and Native metadata changes
prevent attributing the entire delta to the context repair alone.

Job 586 published these exact retained normal-load results through
`python3 -m tools.eval measure --verification-census` to
`experiments/measure/rungs/04-isolation/2026-11-12-08.csv`. Its six numbers are
29,422 definitions, 29,422 compiled and 8,263 accepted; running, live-replaceable
and native totals remain blank for this stage. Failed/incomplete loads preserve
unknown tier and execution status, while contributing no accepted program.
Missing attempt records still remain unknown. The prior measured running image
remains 9,670 verified of 29,417 running definitions.

Raw admission evidence is `raw/verified-census-20261112T185617Z`; job timing is
`raw/steps-verified-context-local-flexible-loop-20261112`. The queue's sampled
process-tree RSS sum peaked at 35,598,508,032 bytes inside its 40 GiB budget;
shared pages count once per process, so this is not physical memory attribution.
No trusted retry, JIT export, AOT link or workload boot is claimed by this census.
The next compiler iteration targets the largest recorded field-load group and
uses its derived subset before another full confirmation.

### First field-load group, 2026-11-12

Question: does preserving the enclosing input's nominal read profile fix the
largest measured field-load group? The group is derived from all field report
pages by base register class, base BTF type and loaded-field BTF type. Its 394
entries share `mem × trace_iterator × pointer-to-trace_entry`; no function list
participates in the compiler rule. Job 587 rebuilt only those units in the
canonical unit directories, packaged them in the existing preparation folders,
and submitted them to the normal verifier on kernel `82040911a4`.

| Subset outcome | Entries |
|---|---:|
| Verified | 0 |
| Memory bounds | 372 |
| Pointer provenance | 20 |
| Other | 2 |

The enclosing `trace_iterator` now retains its probe-safe read profile even
though a later use casts its loaded `trace_entry` header to a larger event record.
Direct writer/publication cases retain the old path, and a mismatched outer
layout supplies no new profile. The extended existing record-reader control
passed; executable function instructions were unchanged. The subset step took
208 s, including many small stable-numbered guest batches. The next iteration
packs this derived subset into one batch while retaining concurrent guest loads.

This is a failure-class movement, not a verified-count increase. Most entries
now reject scalar reads beyond the nominal header, for example offset 8 with
width 4. The per-entry before/after results are in `field-subset.csv`; full raw
input and load evidence is `raw/verified-field-subset-20261112T192229Z`.
The whole-image published count remains 8,263 until a new complete confirmation.

The next focused run, job 593 on the sole kernel `ef0acdee91`, accepted **29 of
394** entries. Its remaining outcomes were 329 memory-bounds rejections, 14 pointer
provenance rejections, two other rejections and 20 load-infrastructure failures.
The infrastructure failures name missing generated string symbols after the
Native link; they are not verifier refusals. The complete confirmation refreshes
extraction/lowering from the current Native IR rather than treating those loads
as accepted or substituting a name list. Raw evidence is
`raw/verified-field-subset-20261112T195247Z`; its step took 54 s with one derived
batch and parallel guest loads, including canonical incremental lowering and
preparation. The table in `field-subset.csv` now carries this run.

The relaxation applies only to actual scalar-producing loads through non-owned
kernel BTF pointers that already use the existing probe mode. It adds no pointer
capability or executable bounds test. Helpers, stores, managed allocations, NULL
and variable offsets retain their existing treatment. Source option B can promote
trust before bounds analysis, so the read captures its original probe eligibility.
The 26 existing KVM controls passed, including the probe-safe scalar case and the
scalar-address, nullable-field and bounded-stack negative cases. The fixture now
preserves its pointer/NULL choice through volatile pointer spills and explicitly
uses the existing probe-safe record argument for its partial CO-RE declaration;
these repairs prevent LLVM's integer-AND optimization and a short synthetic
record extent from testing unrelated conditions. Jobs 589 and 590 retain the
preceding dependency and fixture failures. No failed control was relabeled as a
pass. Later accesses after an earlier trust promotion still account for bounds
refusals; this focused gain is not yet a whole-image count.

### Specialization refusal classes over the complete corpus

Using each definition's **final** diagnostic in job 580, one definition ends at
unsupported variadic `__SCT__WARN_trap` arguments and 25 end at an unreachable
instruction. All 26 also contain native-sequence markers. Full logs mention
variadic arguments in 1,660 definitions and unreachable instructions in 26;
those overlapping incidences are not the final refusal classes.

The sampled unreachable block in `handle_exit_race` is a post-exit EFAULT block:
its retained IR has a `callbr` whose inline assembly writes `__ex_table` and names
the exceptional successor. Ordinary BPF CFG reachability omits that native edge.
Deleting such a block as ordinary dead code would erase the original fault path.
Native-sequence proofs remain pending; none was built or connected. CORE owns
the generic variadic-declaration/BTF repair for the composition product, with the
same diagnostics supplied in its handoff. These classes provide no demonstrated
verified gain outside the marker set.

### Complete confirmation after the field and import repairs, 2026-11-12

Question: do the enclosing-record read profile, probe-safe scalar relaxation,
typed global declaration repair and fixed-arity emission repair increase normal
admission over the retained isolation corpus?

Setup: one persistent tree, parent `2387d8c0d2` at job start, kernel
`948ca580a7`, 24 requested workers under a 40 GiB job budget. The shared census
selected eight concurrent export workers from its memory budget. All 29,422
entry definitions have an outcome; accepted rows come from ordinary
`BPF_PROG_LOAD` in KVM, without a trusted retry. Source units and the Native build
were retained. The current clean fixed-arity controls passed in 39 s; retained
compiler replay completed; incremental lowering took 58 s, the census 4,032 s,
and the measurement command 25 s.

| Outcome | Definitions |
|---|---:|
| Verified | 10,308 |
| Rejected by the normal verifier | 18,489 |
| Incomplete | 624 |
| Load infrastructure | 1 |
| Total | 29,422 |

Compared with job 580's 8,263 accepted definitions, 2,087 gained admission and
42 lost it: **net +2,045**, reaching **35.0%**. Of the 1,536 definitions lost
between jobs 546 and 580, 1,511 recovered. Relative to job 546, the present
result has 576 gains and 66 losses, a net increase of 510. These are combined
changes across the cohort, not causal attribution of every gain to one patch.
The original 394-entry field-load group now has 33 accepted and 361 rejected
entries, with no missing-string infrastructure failures. Its focused result of
29 accepted was not added to an older whole-image count.

The shared measurement command published this result as
`experiments/measure/rungs/04-isolation/2026-11-12-09*`. Running, live replacement
and native execution remain unknown for this build-time result; the older
booted cohort is separate. The final-refusal histogram sums to exactly 18,489,
counting each rejected definition once. Incomplete and infrastructure outcomes
remain outside that table. Incompletes include 310 instruction-budget endings,
109 load-worker signal-9 endings and 68 jump-complexity endings; a diagnostic
without a completed load verdict is not promoted to an accepted or rejected row.

Raw census: `raw/verified-census-20261112T224011Z`; step logs:
`raw/steps-verified-arity-confirmation-20261112`. All five targets recorded zero
exit status. The queue's final status is nevertheless failed: after measurement,
the shell reported an unterminated quoted string. The shared step script changed
while that long-running interpreter held it open; its current file parses.
This trailing orchestration failure does not erase the completed census and
measurement receipts. Sampled process-tree PSS peaked at 35,087,671,296 bytes
under the 40 GiB limit; the guard recorded no budget breach.

Conclusion: the complete ordinary-load result rises to 10,308 and recovers most
of the typed-global regression. The compiler crash is repaired with fixed,
non-null debug signatures and preserved call structure; the focused tests cover
missing/present source descriptions, four physical signatures, operand bundles
and invoke edges. KOperation proofs remain pending. The next precision change
returns to the largest field-load group and uses its subset before another
complete confirmation; the remaining losses and 625 unknown outcomes limit the
claim to the accepted count above.

### Repeated reads after source trust inference, 2026-11-13

Question: can the largest field-load group retain scalar reads through a larger
source record after option B has already promoted the enclosing pointer's trust?

Setup: kernel `c7ed17bc56`, one persistent isolation tree and Native base, the
same automatically derived 394-entry group, and job 609's complete normal-load
census as the comparison. The new fallback returns only scalar bits and marks
that instruction with the existing untrusted-pointer load mode, so the JIT uses
its existing fault-handled read. It changes neither the register's pointer facts
nor helpers, stores, atomic operations, managed allocations, NULL or variable
offsets. No pointer capability or runtime branch is added.

| Largest field-load group | Before | After |
|---|---:|---:|
| Verified | 33 | 377 |
| Other outcomes | 361 | 17 |
| Total | 394 | 394 |

Job 619 passed all 26 existing KVM controls in 31 s and verified the subset in
20 s. The subset gains 344 accepted definitions and loses none. Its canonical
unit products were reused; no full Source compilation was run. Raw evidence:
`raw/verified-field-subset-20261113T015247Z` and
`raw/steps-verified-repeated-probe-controls-20261113`. `field-subset.csv` carries
this comparison rather than combining selected gains with an older full count.

Job 611 established the original defect: the first oversized read passed, then
the second read of the same pointer rejected after trust promotion. Job 614
confirmed the second read now passes, and also exposed an obsolete negative
expectation: reading scalar bits across a nominal field boundary is deliberately
covered by this relaxation. Case 13 now follows that scalar read with an address
use and must reject the scalar; it was not relabeled as a successful negative
control. Nullable-pointer, scalar-address, variable-offset and stack controls
retain their expected outcomes. The final 26-case suite passes.

Conclusion: preserving the existing probe mode across source trust inference
recovers most of this group while keeping scalar values separate from pointer
capabilities. This is a subset result, not a new whole-image count. The complete
published result remains 10,308 of 29,422 until one full confirmation and the
shared measurement command finish. KOperation families are now being proved
separately by KOPS; their subset results are outside this comparison.

Job 621's attempted full confirmation stopped after six guest transports failed
to return their output archives. The retained rows include 6,892 accepted,
10,428 rejected, 12,101 incomplete and one infrastructure failure. These partial
outcomes are not a replacement count. The census step ran for 5,870 s and the
measurement step did not run. Following the operator's batching instruction,
the next full confirmation waits for the remaining family fixes.

### AOT request ownership on allocation failure, 2026-11-13

Question: can a failed AOT readback release resources belonging to its still-live
source program?

The JIT clones the source's auxiliary structure before allocating its address
table. Previously the cloned native-image pointer was cleared only after all
three initial allocations succeeded. Failure of the program or address-table
allocation could therefore send the borrowed source image to request cleanup.
Kernel `16ad7509b3` moves the existing resource resets immediately after the
auxiliary clone, before the next allocation. It adds no check or call-path work.

Setup: the shared isolation tree and its sole Native image, four parallel guest
load workers and eight independently named PAUSE native-record programs. Each
normal load performs the existing size/data AOT readback and then closes its
source object. The existing host export test also compiles the production
allocation and cleanup statements from stdin, injecting each allocation failure
with and without a poke table. No second kernel source or build is created.

| Control | Outcome | Wall time |
|---|---|---:|
| Host allocation failures before the fix, job 643 | borrowed source image released; assertion failed | 1.64 s |
| Host allocation failures after the fix, job 644 | pass | 11.24 s including existing transport controls |
| Fixed 26-case KVM sample, job 646 | all expected verdicts | 252 s including the sole Native update |
| Native-record AOT readback and close, job 651 | 8 verified loads, 8 complete ELF exports, zero errors | 29 s |

Raw evidence is retained in the queue's job 643/644 logs,
`raw/verified-source-controls-20261113T042129Z` and
`raw/verified-aot-lifetime-20261113T042339Z`; `aot-lifetime.csv` records each owner.
Job 646's first lifetime fixture used duplicate target identities and stopped
before loading. Job 651 uses independently compiled identities and exercises
the intended kernel path. The host fault injection demonstrates the erroneous
ownership path; actual kernel allocation failure was not injected. These results
do not establish that every previously reported module teardown crash has the
same cause. The published whole-image count remains 10,308 of 29,422.

Conclusion: failed request setup now leaves the source image owned by its source,
and normal native-record readback/close succeeds on the tested kernel. The
remaining field grouping was also corrected to retain const, typedef and union
record views. Job 649 reclassified the complete prior census in 23.6 s, exposing
428 read-only untrusted-memory field loads as its largest remaining group;
this diagnostic regrouping changes no admission verdict.

## Tier byte comparison on will, 2026-11-14

Question (coordinator 2026-11-14 12:35): commit `67b7a2020d` says every
definition takes the one trusted load. Does a verifier verdict reach a byte of
the image? Load 20 verified definitions both ways in one verify-only guest,
and compare the JIT images directly with `cmp`.

Setup: will's one tree `/workspaces/store/trees/edit-loop-native`, kernel
`23fc2d8d2da46f55abba534cdf850fdfbeaaf4c4` (contains `ec4ce832c`), image
`inputs/native.bzImage` built 17:45 on 2026-11-14, repository `e90b44f2ec`.
The 20 definitions are the first plan entries whose manifest tier is verified.
One KVM guest, 2,048 MiB, `/image_export --dump-jited-pair`, which loads the
same object three times: verify-only (as the census does), verify-only plus
`BPF_F_TRUSTED_KERNEL`, and verify-only again. Raw:
`raw/verified-jit-tier-bytes-20261114T233216Z/`; table:
`tier-bytes.csv`.

| Comparison | Identical | Differ |
|---|---|---|
| xlated BPF stream, verified vs trusted | 18 / 19 | 1 |
| xlated BPF stream, verified vs repeated verified | 18 / 19 | 1 |
| JIT image, verified vs trusted | 5 / 19 | 14 |
| JIT image, verified vs repeated verified | 5 / 19 | 14 |

`perf_event_task_tick` was refused (-22) in the subset; 19 of 20 answers.

The one xlated difference is a pseudo-ldimm64 immediate half of a map-key
constant (10 in the first load, 11 in the trusted, 12 in the repeat), so it is
load-to-load map-key relocation, present without the flag too. The 14 JIT
differences are all inside call displacements and `movabs` data addresses; the
repeated verified load differs in exactly the same places. No
verifier-emitted instruction differs between the two tiers.

Conclusion: within 20 verified definitions loaded in one guest, the trusted
flag changes no instruction the verifier writes and no JIT instruction except
relocated call and data addresses, which move between two loads of the same
tier as well. A verdict therefore does not reach a byte of the image beyond
addresses that the loader rewrites at every load. This is a bounded sample on
one image, not a proof over the whole image.

## Source-BTF kernel symbol addresses, 2026-11-15

Question: the largest remaining refusal class, `invalid mem access 'scalar'`
(5,289 manifest bodies), refused every prepared definition it reached in job
636's 24-definition subset. Which origin of a scalar address does the verifier
miss?

Setup: will's one tree `/workspaces/store/trees/edit-loop-native`, repository
`161dd9d128`. The base is kernel `dbbe4b477` — this change plus the one KOPS
commit on top of it (`native_kop_rmw_recovery`; `nm` shows it in the image).
`kernel/bpf/verifier.o` compiled 04:24:20, `inputs/native.vmlinux` linked
04:30:59, image 04:31:12: one consistent build of one kernel commit, but not
of this change alone. The 24-definition subset (`REFUSAL_LIMIT=24`) and then
all 5,289 class definitions, of which 3,448 plan entries are prepared. Raw:
`raw/verified-manifest-class-scalar24b-20261115T043108Z/`,
`raw/verified-manifest-class-scalar-full-20261115T043543Z/`; per-definition
table: `address-word.csv`.

Cause, from the logs and from `llvm-objdump -dr` on the prepared objects.
Every kernel symbol a compiled definition names is an extern VAR with a
`ksym:name:` tag, so libbpf resolves it through the source-BTF typed-ksym form
(`insn[0].src_reg = BPF_PSEUDO_BTF_ID`, `insn[1].imm = BPF_BTF_SOURCE`;
`tools/lib/bpf/libbpf.c:6559`), not a plain `ldimm64`. `check_ld_imm` marked
`address_word` in its plain-immediate branch only, so the one form compiled
code uses for `phys_base`, `vmemmap_base`, `page_offset_base` and every other
kernel global arrived as an ordinary scalar and the first load through it was
refused. The verifier already had a gate in the built image (disassembled at
`do_check_insn+0x1f9d`, `cmp $0xffffffff80000000` then the component byte);
the branch that needed it simply did not set the flag.

Change (`78ba825f9`): the source-BTF branch sets `address_word` under the same
condition as the plain form — a component, and an address in the negative
canonical half. A weak or unbound symbol keeps its unknown scalar.

| Selection | Prepared | Verified | Rejected | Incomplete | Load failure |
|---|---:|---:|---:|---:|---:|
| 24-definition subset | 13 | 2 | 11 | 0 | 0 |
| Full class | 3,448 | 672 | 2,564 | 68 | 144 |

The two subset admissions are the exact symbol shapes (`__acpi_osi_setup_darwin`,
`__UNIQUE_ID_rs690_fix_64bit_dma_562`). The 11 subset refusals moved to
shallower rules, which the full class then reproduces in the same proportions:
1, error text still `invalid mem access 'scalar'` on a later, different scalar
(2,159); `ldimm64 failed to find the address for kernel symbol` (100);
`sequence of 65537 jumps` (74); `BPF program is too large` (32); nullable
pointer arithmetic (27); `same insn cannot be used with different pointers`
(24); `invalid mem access 'mem_or_null'` (19); `bitwise operator |= on pointer`
(18); `invalid func unknown#` (16); `bpf_unspec#0` (15).

Limits: this is one image and one class on will, not the whole image, and the
3,448 prepared entries are those the 11-14 00:47 preparation covers, not all
5,289 class bodies. The 144 load failures and 68 incomplete entries are
reported as they stand, not as gains. Because the base carries one KOPS commit
beside this change, the 672 are a gain of the base, not a gain attributable to
`78ba825f9` alone by this run; separating them needs a base built from this
change only. The remaining 2,159 same-text refusals are a second and third
origin, not this rule failing: the failing register is a scalar from a call
whose prototype returns `void *` (419 + the entries whose defining write is a
predicate, below), a narrowed load of a scalar read out of kernel memory, or an
arithmetic result of one.

Conclusion: the address-word rule now covers both encodings of a kernel
address, and the base holding it verifies 672 prepared definitions in this
class that were trusted before — 4.8% of the 14,048-body trusted population
the isolation rung reports.

## Refusal histogram of the retained verify-only census, 2026-11-15

Question: which refusal class should a fix take next, ordered by how many
distinct definitions it can recover, on the current base?

Setup: will's one tree `/workspaces/store/trees/edit-loop-native`; base kernel
`ec59ec433ac52388e9aeb99d0b181f8c8d076081` (`raw/verified-manifest-class-
scalar-full3-20261115T071734Z/image.json`; image 5,014,528 bytes, mtime
07:16:17Z). The census is a verify-only load of 3,448 prepared definitions —
the address-word class's 5,289 manifest bodies, 3,448 of which the 11-14 00:47
preparation covers — over 60 guest batches; every entry is one definition with
its first terminating diagnostic. Command:
`python3 -m tools.eval.refusals --tree <tree> --census <census>/verification
--out <out>`, which is the shared classifier `refusal_histogram(census=...)`
that the measurement itself calls. Outcome split: 318 verified, 575 rejected,
2,530 incomplete, 25 load_infrastructure — incomplete and infrastructure
entries carry an unknown verdict and are excluded from the refusal table, not
counted as refusals.

| Class | Refused definitions | Distinct causes | Most frequent cause |
|---|---:|---:|---|
| pointer_provenance | 468 | 34 | R1 invalid mem access 'scalar' |
| other | 38 | 16 | same insn cannot be used with different pointers |
| memory_bounds | 29 | 16 | invalid access to memory, mem_size=8 off=8 size=8 |
| offset_bounds | 18 | 18 | R5 is ptr_pipe_buffer invalid variable offset |
| memory_alignment | 9 | 5 | misaligned access off (0x0; 0xffffffffffffffff)+52 size 4 |
| pointer_member_access | 5 | 4 | cannot access ptr member prev with moff 8 |
| verifier_limit | 4 | 1 | BPF program is too large. Processed 128000001 insn |
| register_initialization | 2 | 1 | R0 !read_ok |
| loop_bound | 1 | 1 | infinite loop detected at insn 62 |
| stack | 1 | 1 | invalid size of register spill |

Limits: this is one class of the image (the scalar-address class), on one
base, with 2,530 of its 3,448 prepared entries left incomplete — an incomplete
entry is a guest that exhausted its turn before the definition's verdict, so
these counts are a floor for every class, not the image's totals. The published
`2026-11-15` image measurement's histogram is unusable for ordering: it read
image-path load rows, where every definition is loaded with
`BPF_F_TRUSTED_KERNEL` and so carries `trusted_load_ok` rather than a verdict
(labels renamed in `VERIFIED: name the image path's trusted load`). The 11-12
full histogram (8,197 `other`, 5,532 `pointer_provenance`, ...) is the normal
census of that date, not this base.

Conclusion: on this base, over complete verifier verdicts, `pointer_provenance`
is the largest recoverable class by a factor of twelve over the next
(`other`, 38). Within it the top cause is still `R1 invalid mem access
'scalar'`, whose remaining sub-shapes the address-word section above decodes. A
full-image verify-only census over all prepared definitions, not this one
class, is the number the isolation rung's histogram needs; it is the next run.

## Full-image refusal histogram of the published 11-15 census

Question: the section above ordered classes over one 3,448-definition class with
2,530 of its entries incomplete, and said a full-image census was the next run.
What does the histogram say over every prepared definition of the published
baseline?

Setup: the retained census `raw/verified-census-20261115T112238Z` of the
`c8d24aad1` cohort, 31,683 entry definitions, the same file the published
`experiments/measure/rungs/04-isolation` verified count of 10,819 is read from.
Command: `python3 -m tools.eval.refusals --tree
/workspaces/store/trees/edit-loop-native --census
<tree>/raw/verified-census-20261115T112238Z --out
refusal-histogram-20261115.csv`, the same shared classifier the measurement
calls. Outcome split: 10,819 verified, 7,955 rejected, 9,746 incomplete, 3,163
load infrastructure. The table below counts rejected definitions only, once
each, by first terminating diagnostic; its 7,955 rows and its 1,271 distinct
causes both sum to the rejected total exactly. Incomplete and infrastructure
entries carry no verifier verdict and stay out of the table.

| Class | Refused definitions | Distinct causes | Most frequent cause |
|---|---:|---:|---|
| pointer_provenance | 2,554 | 144 | R1 invalid mem access 'scalar' |
| register_initialization | 1,770 | 7 | R12 !read_ok |
| offset_bounds | 1,114 | 346 | R2 is ptr_cpumask invalid variable offset |
| memory_bounds | 1,107 | 537 | invalid access to memory, mem_size=8 off=8 size=8 |
| other | 716 | 43 | scalar pointer offset -9223372036854775808 is not allowed |
| program_context | 218 | 42 | program must be sleepable to call sleepable kfunc |
| memory_alignment | 172 | 25 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 |
| call_structure | 106 | 70 | recursive call from a function to itself |
| btf_prototype | 58 | 29 | arg#0 has unsupported set of tags |
| ownership | 57 | 2 | R1 must be referenced or trusted |
| verifier_limit | 40 | 2 | The sequence of 1,048,577 jumps is too complex |
| stack | 30 | 16 | invalid size of register spill |
| global_linkage | 5 | 1 | callback function not static |
| pointer_member_access | 5 | 4 | cannot access ptr member with off 0 size 4 |
| loop_bound | 1 | 1 | infinite loop detected at insn 92 |
| return_abi | 1 | 1 | global function return value not void or scalar |
| scalar_argument | 1 | 1 | R2 is not a scalar |

Two classes hold 54% of every refusal. `pointer_provenance` keeps its position
from the single-class census — its top cause is the same `R1 invalid mem access
'scalar'` — but `register_initialization` is second at 1,770 definitions over
only 7 distinct causes, one cause (`R12 !read_ok`) accounting for the class. That
is one shape repeated 1,770 times, not a long tail, so it is cheaper to diagnose
than its rank suggests.

The 3,163 load-infrastructure entries are not refusals: their `load_error` is
`-2` (ENOENT) for every one of them, so the loader found no object at the path
its batch's `files.json` names. This is an infrastructure loss, not a verdict, and
it is 10% of the entry population — an unknown floor under both the verified
count and this table, not a bias in either direction. Prepared-object mtimes
cannot date the loss: 3,128 of the 3,163 objects, 1,536 of the 10,819 verified
and 5,471 of the 7,955 rejected ones were all rewritten after that census's
`entries.csv` (11-15 14:35), so later packaging passes replaced the files and
erased the evidence of which state the loader saw.

Limits: one base (`c8d24aad1`), one census, first terminating diagnostic only —
a definition that later meets a second class appears once, under its first. The
incomplete 9,746 are unknown, so every row is a floor.

Conclusion: the image's largest recoverable class is still `pointer_provenance`
(2,554), and the cheapest-to-diagnose class is `register_initialization` (1,770
over 7 causes). Ordering by refused definitions is now possible on the whole
image rather than on one class.

### The 3,163 ENOENT entries were a concurrent-writer race

The section above leaves 3,163 entries with `load_error` -2 (ENOENT) and cannot
date the loss from prepared-object mtimes. The batch `files.json` does date it.
Each batch names every object's prepared path; sampling the first 40 such entries
of `batch-000` and comparing that path's mtime with the mtime of the batch's own
`objects/verifications.json` (11-15 11:56) puts all 40 objects **after** the
batch ran — the object at the named path was replaced while or after that batch
loaded it. Batch-level counts and run times agree: `batch-000` 203 of 2,016,
`batch-002` 251 of 2,020 (12:04), `batch-009` 134 of 2,005 (13:48) — every batch
that overlapped a packaging pass carries the class, and the count per batch is
the share of its objects that pass rewrote.

The cause is the one job 832 was resubmitted to remove: a second writer
(`tools.aot.census --output inputs/prepared`) repackaging the same tree while the
first census loaded from it. `verified-census: verified-inputs` orders packaging
before the census inside one job, so the ordering holds only while exactly one
job touches the tree.

Consequence for the published count: 3,163 entries are unknown, not refused, and
they are unknown because of the harness, not the verifier. They are a floor
under both the verified count and the refusal table, in either direction —
whichever verdict those definitions would have had is simply absent. Job 832
runs as the only writer, so its census gives these entries a verdict instead of
an ENOENT; that is the check that closes this finding.

### The 1,770-definition class is one register, r12, cleared by a helper call

The full-image histogram ranks `register_initialization` second with 1,770
definitions, 1,668 of them ending at the same diagnostic, `R12 !read_ok`. R12
is a real register of this kernel: `include/uapi/linux/bpf.h:75` declares
`BPF_REG_12 = 12`, `include/linux/filter.h:53` aliases it to `BPF_REG_ARG6`,
and `bpf_arg_regno` places the sixth x86 argument in it. So the class is one
register and one cleared-liveness path, not 1,770 independent refusals, and not
an out-of-range encoding.

Cause, from `raw/verified-census-20261115T112238Z` and the object it loaded.
`object-0_119.o` (`sysvec_reschedule_ipi`) rejects at verifier instruction 69,
and the diagnostic quotes the sequence:

```
59: (b4) w12 = 0                ; R12=0
...
63: (85) call bpf_get_current_task_btf#158
...
66: (16) if w1 == 0x0 goto pc+2
69: (bc) w0 = w12              ; R12 !read_ok
```

`b4 0c` puts 12 in `dst_reg` and `bc c0` puts 12 in `src_reg`;
`llvm-objdump` prints both as `<unknown>` because its BPF register table stops
at r10. The value is written at 59 and read at 69, and the only event between
them that can drop it is the helper call at 63. `kernel/bpf/verifier.c:1805`
lists the caller-saved set as `BPF_REG_0 … BPF_REG_5, BPF_REG_ARG6`, so a
helper call clears R12 by the ABI's own rule, and the read at 69 then sees an
uninitialized register. The branch at 66 is not the cause: it saves states, and
a saved state only carries what the call left.

That makes this the proof-helper preservation class, not a register-encoding
bug. A KOperation region's restore carries a
`proof_helper_preserve_mask` per descriptor (`verifier.c:5833`), and a
proof-only helper should not clear an argument register whose value the region
still needs. On the current pin (`a7f4337b7`) that mask includes ARG6, the fix
having landed as `12816872d` on `fa4c32bac`. The 1,770 entries are the older
`c8d24aad1` cohort, so they describe a defect that is already repaired on the
base the next census runs on, and their recovery is that census's to report,
not a new emitter change.

Correction recorded: an earlier version of this section claimed R12 was
outside the ISA's r0–r10 and proposed naming r0 instead. KOPS showed
`BPF_REG_12` is declared in this kernel's UAPI and maps to native R9, so
renaming the register would change which physical register carries the value —
the class is a lost value across a call boundary, not a misnamed register.

Limits: diagnosed on one object; the shared cause is inferred from the
identical diagnostic across 1,668 entries, not from disassembling each. This
section records the mechanism and the evidence, not a patch. The count stays
0 recovered until a census runs on the current base.

### The batch-000 replay: 3 loads to 2,016 rows, and a kernel NULL deref on the way

Two independent defects hid behind the 31,258 `incomplete` rows of census 846, and a third one was in the kernel.

**One: a per-in-flight-load figure replaced a measured one.** `5d5c7c2f4b` raised the divisor at `runtime/aot/image_export.c` from `d26cfa4daa`'s measured 1536 MiB to 3072 without a measurement. A 6144 MiB guest reports 6143 MiB of MemTotal, so `6143/3072 = 1` worker, and every one of 846's seventeen batches printed `export load workers: 1` and attempted between 1 and 72 of its 2,016 planned loads. Restoring 1536 gives `6143/1536 = 3`, and the cap moved into `export_workers()` (`image_export.c:469`) with five asserts in `test_image_export_workers.c:97-105`.

**Two: the driver's five-second drain cutoff.** The driver 846 ran was built at 11:09, before `de910c01ac` (19:43) stopped a reaped worker's slot from expiring while it released verifier state. Both defects were live in 846.

Replaying 846's batch-000 on the repaired driver, at the census's own 6144 MiB / 4 requested / 60 CPU-s (`verified-batch-control`, job 859), **began 247 loads and completed 225** — against 846's 3 — with three `AOT load begin` lines concurrent on the console. The worker fix is confirmed in a real guest, not only in the C harness.

That replay then died, and the reason was not a timeout. The guest panicked:

```
BUG: kernel NULL pointer dereference, address: 0000000000000040
#PF: supervisor read access in kernel mode   CR2: 0000000000000040
RIP: 0010:lower_kop_proof_regions+0x52b/0x6e0
Call Trace: bpf_check -> bpf_prog_load -> __sys_bpf
```

Disassembling the guest's own `native.vmlinux` at `ffffffff8135c79b` (symbol `ffffffff8135c270` plus 0x52b) gives `mov 0x140(%r13),%rsi` then `movzwl 0x40(%rsi),%esi`, with `rsi = 0`. `CR2` is 0x40 rather than 0x140, so the base register held a valid descriptor and the **loaded** pointer was NULL: `desc->kop`. The offset identifies the read as `kop->proof_helper_preserve_mask` (`verifier.c:5842`), reached because `bpf_add_kfunc_call` had reallocated and sorted the descriptor table, leaving the earlier `desc` stale (`verifier.c:5711`). The same function already guarded this at 3238 with `if (!desc || !desc->kop) return -EFAULT;`, and its comment records the identical `NULL+0x28` panic from an earlier round.

Isolated probes did not reproduce it (`object-0_79.o` alone verified; `0_790`+`0_79` at two workers clean; `0_779.o` alone budget-stopped), which is what a stale-pointer defect looks like: it needs the inbound set large enough to grow the table while a load is in flight.

KOPS owned the fix (`035a7de1187`: the guard plus a snapshot of the immutable `kop` and `flags` before any table growth) and rebuilt Native. Its replay of the same batch-000 on the repaired kernel (job 867) returned:

| tier | rows |
| --- | --- |
| verified | 1,234 |
| rejected | 634 |
| budget_exceeded | 55 |
| incomplete (`load worker ended during this load (signal 9)`) | 56 |
| load_infrastructure (`ldimm64` symbol miss) | 37 |
| **planned / load rows / missing** | **2,016 / 2,016 / 0** |

Sixteen kernel Oops: none. The guest reached `RT_COMPONENT_COMPLETE`. A batch that had produced one verified row now produces 1,234, and every planned load has a verdict row.

This is one batch, not the census. The 43 `signal 9` incompletes are the guest OOM killer's, and the 26 recorded OOM events with them; the published isolation count still waits for all seventeen batches on one tree.

#### What the replay proves, stated against its own transcript

The 867 transcript reconciles exactly: 2,089 `AOT load begin` for 2,016 objects, of which 73 were retried; 1,918 `complete` plus 98 `stopped` equals 2,016 verdict-carrying attempts. Tracking the in-flight set object by object gives a **peak of 3 simultaneous loads**, which is `6143/1536 = 3` — the divisor `d26cfa4daa` measured and `88d07fb978` restored. The 11-15 census, by contrast, ran `--memory-mib 4096 --load-jobs 0`: `export_workers` reads 0 as the host CPU count and caps it by `4096/1536 = 2`, and its batch-000 console shows two concurrent loads. So the comparison is **11-15: 4,096 MiB / 2 workers / no CPU budget** against **this census: 6,144 MiB / 3 workers / 60 s budget**, and the 862 -> 1,234 movement in batch-000 carries the settings change with it, not the kernel fixes alone. The 10,819 verified of 11-15 is a 4096/2/no-budget number and must be quoted with those settings when the new census is compared to it.
