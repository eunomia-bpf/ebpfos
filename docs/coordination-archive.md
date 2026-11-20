# Coordinator texts kept out of docs/user-instruction.md

docs/user-instruction.md holds the operator's words only (coordinator rule, 2026-11-20 03:31 UTC;
AGENTS.md "Rule hygiene"). The coordinator plans, reviews, adjustments and lane handoffs that had
accumulated in that file between 2026-10-10 and 2026-10-28 are kept here verbatim, in their original
order, grouped under the section heading they appeared beneath. Nothing is paraphrased, nothing is dropped.

The file's own declaration of the mixture, written 2026-10-25, was:
"Lane-directed coordinator messages quoted above (at lines 228, 232, 241, 483, 521 and 571-586)
are coordinator text, not operator statements."

## Lessons reading and consolidation (2026-10-10)

“Coordinator: archive/lessons/ now has about 1,290 files, more than any lane can read, which defeats the purpose (avoid repeating traps). Commit what you have, then put a "Must read" section at the top of docs/lessons.md: at most 30 lessons, the ones whose traps current lanes are most likely to repeat (process, verification model, compilation and lifting, measurement, infrastructure), one line each. Merge near-duplicate lesson files into one where they describe the same problem (move, never delete content). New lessons from now on only for genuinely new problems.”

## 2026-10-11: PX2 returns to ranked core blockers

> Coordinator: the recovery and payload-ownership series has produced about eight closely related prototypes in an hour; publish the current one, write one summary lesson for the series, and stop it. Return to the critical path: take WK's blocking-callee ranking and its verifier-limit and loop-bound clusters, pick the core functions that block the most closures, and for each one answer with a prototype what generic compiler transformation (loop splitting into verified steps, block outlining, bound recovery) would let the stock verifier admit it under unchanged limits, executed against native Linux run separately. One function family per prototype; no further replacement-protocol variants until the core blockers are covered.

## 2026-10-12: WK kernel image build retention

> Disk: keep at most the two newest kernel image build trees (.build/wk-typed-store-*) plus any one in active use; remove the others once a newer image is verified (they are rebuildable from the committed kernel pin).

Coordinator: 23 of your KVM guests (kernel .build/p-l1-image-852c2c8c4) were left running for 28-62 minutes after their controller had exited (parent PID 1), holding about 20 GB and causing 16 single-process OOM kills in an hour; I killed them. Make every guest you start bounded and owned: a wall-clock timeout on the guest, guest power-off at the end of the test, and the guest killed when its controller exits (process group or parent-death signal). Apply this to your test harness generically, record the trap in archive/lessons/, and check no other lane's harness has the same gap (tell the coordinator through your report if one does). Commit what you have first.

## 2026-10-12 WK cache-only raw retirement

> Coordinator: the disk went from 84% to 93% in one hour; your raw run directories are about 6.6 GB each (results/wk-20261012T082200Z) and image build trees about 2 GB each. Once a run's analysis and CSV are pushed (as you already do), keep only what your content-addressed cache actually reads, compressed, and delete the rest of that run's raw directory; keep at most the two newest image build trees plus one in use. Target: the disk stays below 85%. Commit what you have first.

## 2026-10-15: route, whole module, class-wide PoCs

Coordinator plan from these statements:
- Target: one whole large module (a driver, a filesystem or another complete module) runs as verified eBPF in place of the native one, keeping only a small native set. WK ranks modules by readiness first.
- Each failure class is fixed as a whole: one mechanism per class, built as a PoC on representative cases and then applied to the whole class. It is judged by how many instances of the class disappear, not by first-stop admissions function by function.
- The classes and their owners:
  - Kernel data representation, meaning globals as real typed kernel objects and pointer loads that keep their types (U, V).
  - Checked indirect dispatch and function addresses (SC, P).
  - Native call ABI adapters and bindings (P).
  - Explicit NULL checks where non-NULL cannot be proven (V).
  - Iteration budgets for loops the verifier cannot bound (U).
  - PX2 de-risks the dispatch and budget mechanisms first.
- Safety is never weakened: an unproven fact becomes an explicit check whose failure path traps or returns an error.

Coordinator rule: the hourly check keeps a history of the main metric (the chosen module's admission, the BusyBox open-boundary count and the whole-image counts). When it has not clearly risen for 3-6 hours, the check stops redirecting lanes and does a route review: why it is stuck, whether the approach itself is wrong, and what to change. The result goes to the operator.

Coordinator: the readiness ranking had offered 8250 (129 functions), tracefs (52) and pidfs (33). The target becomes a whole subsystem: kernel/sched, the entire scheduler (about 830 functions in the image; 17% own-body admitted historically, with real eBPF callees). The alternate is the VFS core (fs/*.c, about 1,680 functions).

Coordinator: "admitted" so far means accepted by the verifier at load time, not running in place. As of 2026-10-15 05:12, one function (randomize_page) runs from verified eBPF at its real Linux entry during BusyBox, and per-call cost has not been measured. Next steps:
- RT routes every admitted function at its real entry automatically.
- PX2 measures per-call cost against native and attributes it.
- WK reports "running at real entry" and "per-call cost" as the headline, ahead of admission.

Coordinator plan:
- One live-update framework (RT) makes every admitted function run in place. The compiled version is activated at the function's own entry so that the kernel's existing callers use it, with no per-function setup.
- Every function is then checked one by one, automatically: a differential run against native Linux and its per-call cost.
- Overhead targets:
  - Prefer static proofs over inserted checks, and count every inserted check (V).
  - Calls into native functions are plain direct calls with no wrapper (P).
  - Loops use proven bounds and keep state in registers; splitting and budgets are the last resort, and their cost is measured (U).
  - PX2 measures and attributes the remaining cost.

Coordinator (2026-10-15): add two columns to the target-module and BusyBox lines in STATUS, taken from RT's and PX2's results: "running at real entry" (functions actually executing as eBPF in place of the native function) and "per-call cost against native". Admission alone is no longer the headline.

Coordinator plan:
- Activation works like linking. At switch time the framework resolves each function once and updates its call sites (or a single call slot), the way a linker or the kernel's static_call does. Calls then go straight to the compiled code, with nothing added on the per-call path. Quiescence and version checks happen only at switch time.
- Scale: every admitted function is put in place automatically by that framework, first all admitted kernel/sched and BusyBox functions, then every admitted function in the image. The in-place count must grow by orders of magnitude, not one function at a time.

Coordinator: no further timing studies for now. Read the actual code instead: the JIT output and the call path of the functions with the largest gaps, compared instruction by instruction with the native function. Remove every extra instruction by design. Target: within a few nanoseconds of native.

Coordinator plan:
- Link the whole module (all of kernel/sched) as one unit, not a subset of functions.
- After the verifier accepts the code, the switched-in version runs as ordinary native code linked like a module. Calls do not pass through the eBPF program runtime.

Coordinator plan: link on demand. Every function, once verified, is linked on its own, the way a dynamic linker resolves a symbol. Its callers, native or compiled, are bound to it directly at the next switch point. A function that is not yet verified keeps its native version. The module is complete when every one of its functions is resolved to its compiled version. No step waits for the whole module. Progress is the number of functions linked in place, by module.

Coordinator plan: lanes now hedge across different directions instead of all serving one route.
- Route A, on-demand linking of verified functions in kernel/sched: RT links, P and SC remove compile blockers, U and V apply the class mechanisms.
- Route B, explicit checks everywhere: PX2 compiles every kernel/sched function with an explicit check wherever a fact is unproven, and measures how many functions become admissible and at what per-call cost.
- Route C, a second target: WK also measures the VFS core cut, so another module is ready if the scheduler stalls.

Coordinator plan: three new assistant lanes.
- SCH links kernel/sched end to end on demand, file by file.
- EV defines the research questions and runs the evaluation experiments now.
- PP builds per-process component versions for agent self-evolution: different processes bind different versions of a component and share the rest.

Coordinator: yes. The usefulness experiment targets ordinary kernel code that has no existing extension hook (the scheduler already has sched_ext): a driver, filesystem or other subsystem code that is already linkable in place. An agent changes it, the change is verified and switched in live, and the benefit is measured.

Coordinator plan:
- Five assistant lanes on assistant model: WK (measurement and evaluation), U (typed storage, loops, the scheduler file push), V (pointers, NULL, trust), P (native ABI, bindings, checked dispatch) and RT (on-demand linking, per-process versions).
- No lane waits for another. Each lane pulls its own failure logs and measures its own change with its own scoped run. When it needs a piece owned by another lane, it builds the minimal generic piece itself in the shared code and notes it in the commit message.

Coordinator: one fast PoC per remaining scheduler class, on representative functions first, then on the whole class:
- P: the native prototype mismatch.
- V: the BTF size that cannot be determined.
- U: unbounded per-CPU offsets and fixed-memory write authority.

> 实在不行额外补充一些安全证明 annotation 也行  (operator, quoted inside this plan in the original file)

Coordinator plan: use type- and field-level hints, not per-call checks, as the main lever. Annotations are checked, type- or field-level, and kept in one separate file.
- A hint states an invariant once for a type or field: never NULL after initialization, index below nr_cpu_ids, points to a typed kernel object. It is inferred from the whole image where possible and written by hand where not.
- Every write to that field is checked against the hint, and reads assume it. Hot read paths therefore pay nothing, and one hint unblocks every function that reads the field.
- An inserted check is the fallback, only where there is neither a proof nor a hint, and its cost is reported.

Coordinator plan: hints are not a hand-maintained file. They come from three sources:
1. Inference over the whole image: for each field, the compiler analyses every writer. If every write after initialization stores a non-NULL value, an in-range index or a typed object, the fact is derived automatically.
2. Annotations Linux already carries, harvested from the unmodified source: __rcu, __percpu, __counted_by, lockdep assertions, and the facts implied by BUG_ON/WARN_ON guards.
3. Proposals from an agent or tool for whatever remains.

Coordinator analysis and plan:
- Linking scales; we limited it to the scheduler and BusyBox cohort. The whole image already has about 3,270 functions that verified on their own (the last full run, with real eBPF callees), yet only 364 are linked in place.
- The step now: run one whole-image verification with the open boundary and the latest compiler, then link every function that passes, in batches at switch points, with automatic differential checks and sampled per-call cost. The in-place count should move from hundreds to thousands.
- Verification is the real limit on scale. The lever there is whole-image hint inference (one fact per field unblocks every reader), not per-class fixes.

Coordinator review of 2026-10-01..17:
- What advanced for real:
  - Compilation of unmodified source (about 88% of the image).
  - The runtime: live switching, layout migration, rollback, on-demand linking at a function's own entry, per-call cost near native for simple functions.
  - The first evaluation and usefulness results.
- The detour was the metric. The headline changed six times: closure-complete, BusyBox closure, open boundary, whole module, in place, on demand. Each change reset the target, while the real constraint stayed the same from day one: verifier admission, around 15%.
- The operator's original goal (2026-10-01): the whole OS dynamically composable and replaceable, different processes able to run different OS components, and agents evolving the OS. Coverage serves that goal but is not the goal itself.

Coordinator plan:
- A one-time assistant task (PR) reviews every prototype (about 717 under archive/experiments/proto/ plus the evaluation and runtime experiments) in docs/poc-review-2026-10-17.md. For each prototype it records the question, the result and the status (adopted, superseded or not adopted), groups them by theme, lists the gaps, and names the next PoCs to run before building into the formal system.
- A second one-time task (RO) starts after PR finishes and organizes the repository: docs/repo-layout.md, archiving superseded prototypes with every reference updated, an index of prototypes, lesson consolidation, and moving bulky uncited data out of git.

Coordinator: WK classifies every compiled function that does not verify (about 4,500 in the open-boundary census) into three groups:
- Failures a field hint can remove: a missing NULL, bound, trust or write-authority fact.
- Failures a hint cannot remove: ABI, indirect calls, code shape, loops, verifier limits, missing bindings.
- Unknown.
For each group WK reports the size, the top causes and the owner, plus an estimate of the ceiling: how many functions would verify if every hint-able fact held. The result goes into one short analysis with a CSV.

Coordinator plan for the usefulness experiments:
- Existing evidence:
  - A live kernel accounting change gave 26.1%, 31.6% and 20.2% on three workloads (experiments/eval/usefulness/accounting-analysis.md).
  - A memory-locking change cut a batch cost by about 60%, under narrow conditions.
  - No scheduler-policy benefit is established yet.
- Needed experiments:
  1. Agent evolution on 3-4 targets with no existing hook: memory allocation paths, file and pipe paths, and process creation/exec. Each runs real local applications (BusyBox scripts, tar, find, sort, a database on tmpfs) and measures the application speedup over native defaults, the time an evolution round takes, and how many bad proposals are rejected.
  2. Per-process versions: two co-running applications whose best policies conflict. Per-process versions beat any single global choice.
  3. Per-process specialization of a hot path: fold the configuration and drop unused generality, then measure syscall and application latency.
  4. Costs alongside: unchanged-code overhead (about 7% on the first matched function), switch pause and rollback.
- Baselines: native Linux, and sched_ext/struct_ops where a hook exists, to show we match there and also reach code with no hook.

Coordinator:
- Coverage is reported as one number, the whole image.
- Per-process and agent-evolution demonstrations use components that are already linked (memory allocation, file and pipe paths, accounting), not the scheduler.
- U returns to whole-image hints.
- There are isolated PoCs for typed per-CPU access, RCU replacement controls and interrupt-work retries, but no composed one. P's acceptance PoC #2 (composable boundary contracts) now takes the scheduler's entry contexts as its test case: runqueue lock held by the native caller, interrupts off, RCU read side and per-CPU access.

Coordinator: not yet as a simple operation. Linking is driven by WK's verified lists, in batches, through per-experiment runners. RT now builds one interface: give any list of function names, then link or unlink them at the next switch point. The interface checks each function (verified on the current image, has a native entry, not excluded by context) and reports a reason for every refusal. Per-process selection follows on the same interface.

Coordinator plan:
- Framework first: one pipeline that every lane uses: compile, verify, link or unlink any named list of functions at a switch point, differential check, measure. The per-experiment runners move onto it. RT owns the link/switch interface, WK the measurement side, and P/U/V the compiler side.
- The repository layout was organized once already (docs/repo-layout.md, 711 prototypes archived). Product code under experiments/ that duplicates the framework is folded into it.
- PoC progress lives in one table, docs/acceptance-pocs.md, with one row per acceptance PoC (owner, status, result, landed commit). Each owner updates its own row.

Coordinator plan:
- Close the three gaps against the novelty claim, with PoCs time-boxed to 6 hours each:
  - RT: per-process versions of two different implementations sharing kernel state, with checked compatibility.
  - WK: the complete agent-evolution loop on hook-free code with a measured application benefit.
  - P: semantic boundary contracts.
- Build working functional components, not only individual functions. Each is a complete subsystem path replaced in place as one unit, switched live and differential-checked under a workload: the pipe path, the memory allocation path, and the accounting component.

Coordinator route review, 2026-10-19 06:40 (no new operator words): the whole-image linked count has stayed near 3,550-3,580 for about nine hours. Of the 4,573 verified functions, the unlinked rest are refused at entry, lack an image entry, or are refused at run time. Field hints failed acceptance twice. Coverage with the current verifier approach is levelling off near 17%.
Change:
- Coverage continues with P and V on the largest verification and entry-refusal classes.
- RT: the per-process versions demonstration.
- WK: agent evolution and application benefit.
- U: the safety experiment (RQ4). Inject faulty replacement versions (out of bounds, NULL, endless loop, wrong field writes) and show each is rejected or rolled back. Compare with native patching, where the same faults reach the running kernel.

Coordinator change, 2026-10-20:
- Three lanes instead of five. RT: per-process versions and linking. WK: evaluation, meaning agent evolution, overhead (taking over U's RQ2 work) and the paper numbers. P: compiler and coverage. U and V stop.
- Fresh sessions with short standing tasks, so context does not grow without bound and each run stays cheap.
- Reports are one short paragraph plus a CSV, with one commit per verified step and no long documents.

## WK evaluation takeover (2026-10-20)

Coordinator change, 2026-10-24 (back to five lanes, assistant model, fresh short sessions as before):
- RT: per-process versions and batch linking. WK: evaluation (agent evolution, overhead, STATUS).
- P: link entry_check refusals and compiler lowering or ABI gaps.
- U: verifier stops through field-level hints, inferred across the image and harvested from kernel annotations, checked at writes.
- V: verified functions not yet running in place (no native entry in the image, or refused at run time), fixed generically in the framework's link path.
- Also 2026-10-24: a stale .git/index.lock (10-21 10:14) blocked every lane's commits for 2.5 days and the disk filled to 100%. Lanes now remove a lock older than 10 minutes themselves when no git process is running, and an hourly disk guard prunes idle build trees.

## Linking as its own contribution (2026-10-24)

Coordinator plan, 2026-10-24:
- Linking no longer requires a verified version. A version may be native code built from changed source (trusted like a module) or verified eBPF (the strongest trust tier). Verification (P, U) continues in parallel.
- Linking alone resembles livepatch and DynAMOS (concurrent versions through per-call trampolines, 1-8% overhead, manual updates, no compatibility checks). The linking contribution must therefore come from: per-process binding with no per-call cost (per-process kernel text views over shared data); automatic link-time compatibility checks between co-running versions on shared state; every function relinkable, with automatic link units for inlined and static functions; and all-or-nothing link transactions at scale.
- RT: per-process binding and the compatibility check. V: whole-kernel relinkability, link units and transactions. WK: per-process trials of real upstream stable fixes against livepatch, plus agent evolution.

Coordinator review of the linking design, 2026-10-24:
- Global layer (function_entries.c): every function keeps a five-byte entry NOP; a journal of slots switches all of them to direct jumps through the stock batched text patcher or direct ftrace, with rollback, and keeps old code for frames still running. No per-call cost. Limits: two generations, old code never retired, an extra stop_machine per switch, only verified BPF targets, no per-task transition for changed versions.
- Per-process layer (task_views.c): a per-task syscall table, inherited at fork and changed only at the task's own syscall boundary. Each entry is a separately compiled graph with private copies of its callees. Interrupts and kernel threads stay on the global binding, which is the right domain. The private copies are static linking: a fix linked globally does not reach them.
- Per-object layer (function_views.*): resolve once at object creation. It is designed but no kernel object uses it yet.
- Decisions: drop the per-address-space text views. Bind per process at the syscall table and per object at creation. A per-process version contains only the changed functions; the rest go through the global entry. V adds native versions, more generations, link units, retirement through synchronize_rcu_tasks and a per-task transition for changed units.

Coordinator review, 2026-10-24:
- Duplication: in three days RT added 268 experiment directories and 1,153 code files, WK 147 and 538. The repository has 8,420 experiment directories and 943 per-experiment report scripts. At least four separate analyses of field writes exist (P, U, RT and the old process-version experiments). Over three days RT also produced many lifecycle variants of the same credential-query syscalls.
- Decisions: experiment directories hold only config, CSV and analysis.md. Guests run through tools/kvm_guest.py and runtime/pipeline.py. U owns one shared source-effects analysis in tools/componentizer/effects, used for hints (U), the version compatibility check (RT) and entry audits (P). RT moves per-process versions to a real component with measured benefit. WK rewrites docs/acceptance-pocs.md as the list of paper claims with acceptance tests.
- PoCs: none of the eight acceptance PoCs is accepted, and the linking claims are not in the list yet.

Coordinator decision, 2026-10-24: guarantee the change, not the whole kernel.
- What verification gives today: the eBPF body is memory safe, terminates, and calls native functions with prototype-correct arguments. It does not give functional correctness or preservation of shared-state invariants (field values, lock, RCU and refcount protocol), which is the real risk of replacing kernel code. Verifying unmodified source adds no guarantee over the already trusted native code.
- New guarantee: unchanged functions stay native. A changed function is admitted at link time only if:
  - it is memory safe and terminates, proved directly or after compiler-inserted checks in that function only, with hints first;
  - its source-derived effects on shared state stay within the original version's, unless an extension is declared;
  - it is bound only for selected processes and rolls back on a fault.
- Verification work then scales with the size of the change, not with the kernel. Compile coverage (73%) becomes the editable surface; direct-verification coverage (about 22%) becomes the no-check surface.
- First measurement: WK's study of about 100 real stable commits (functions changed, compile, verify, verify with checks, effects check). P adds a checked compile mode. U's effects tool also checks contracts at link time.
- Related work to cover: KFlex (verifier plus inserted run-time checks, for hook extensions), and differential or regression verification (SymDiff, differential assertion checking).

> Coordinator 2026-10-24 10:30 UTC: /workspaces filled to 100% at about 10:10 and your last run failed. The volume is now 192 GiB. Re-check git status, re-run the interrupted step, and keep caches and scratch in /var/tmp (cap 40 GB).

Coordinator adjustment, 2026-10-24 16:20 UTC (change study result):
- Of 100 real stable fixes, 3 reach the verifier: 1 is admitted directly and none more after inserted checks. 62 stop at extern binding failures before the verifier. 77 have unresolved source effects, and none passes the effects check.
- The blocker is our binding and effects tooling, not the verifier.
- The change study (experiments/wk-change-study/results.csv) becomes the shared benchmark. P fixes the binding classes, U the effects classes, and WK splits the remaining 38 fixes by their stopping stage and reruns the study after each fix.

Coordinator adjustment, 2026-10-25 01:45 UTC (census regression):
- The fresh census (link-census/20261024T075946Z) measures 1,465/20,965 in place, against 3,707 before. 2,341 names were lost and 99 gained, with no attribution yet.
- WK attributes the loss with a 2x2 of old and new compiler against old and new image on about 200 lost names, restores what was lost, and reruns the census with the current compiler.
- No-loss rule: every compiler or framework change is first run on the frozen in-place name lists and reports its losses.
- Change study at the same point: 53/100 fixes reach the verifier (3 before), 7 functions admitted (2 direct, 5 with inserted checks) and binding failures down to 5 fixes. Effects remain the blocker: 4/103 pairs complete, none pass containment.
- Route change for U, 2026-10-25 (stall rule: 2 to 4 of 103 effect pairs complete in about 9 hours). The effects check becomes differential. It slices forward from the changed instructions to the effects that depend on the change. Only those effects must be resolved and covered by an effect of the same kind in the original. Effects that do not depend on the change are identical in both versions and need no description.

Coordinator note, 2026-10-25 05:30 UTC:
- Organization: since the 10-24 cleanup, lanes created 153 experiment directories with only config, CSV and analysis, plus 6 family-level WK census scripts, and changed shared tools instead.
- Regression: the frozen lists are the reference lists and did not regress. The census fell from 3,707 to 1,465. On the old image, the historical recipe links 174/200 sampled lost names and the current framework links 2/200; all 200 compiled bodies match. The cause is our current linking recipe: it replaces already-bound stock kfuncs such as bpf_iter_num_next with compiled providers instead of binding native callees to existing kernel symbols. P restores the historical binding behaviour. WK bisects the introducing commit and reruns the census.

Coordinator review, 2026-10-25:
- design.md was last updated 2026-10-12. The open boundary, link-style activation, on-demand linking, native versions, the change guarantee and differential effects were all implemented without a revised design. Two consequences: the 3,707 to 1,465 regression came from a silently changed link recipe, and the documents no longer describe the system.
- Scale evidence after four weeks: 16,540/20,965 compile (79%). At most about 22% passed the stock verifier, and 1,465 are in place after the regression. Of 142 changed functions from 100 real fixes, 7 are admitted. Static verification (P3) and all-eBPF (P1) do not reach the whole kernel. The linking mechanism does.
- Design-first phase: lanes finish their current step, stop new features and measure whole-kernel feasibility: F1 relinkability (V), F2 binding domains (RT), F3a contract split (U), F3b native compile with run-time checks (P, after the regression repair) and F4 end-to-end overhead (WK). The revised design is written from these numbers before implementation resumes.
- Proposed revision, which needs the operator's decision because it changes P1 and P3: unchanged code stays native. A changed function is checked statically where the verifier or the differential contract proves it, and otherwise by compiler-inserted run-time checks (stores against the original's write set, fault-protected loads, loop budgets, kCFI), with per-process binding and rollback on a violation. Verified eBPF becomes the check-free fast path.

Coordinator changes, 2026-10-25:
- The end state stays: all code is eBPF, all statically verified. The run-time-check proposal is withdrawn, and the checked compile mode is retired.
- docs/design.md is restored to its 2026-10-12 text. The current staged plan is a separate supplement section (`d236623379`); the original text is not rewritten.
- Organization phase: lanes finish their current step and then only organize code in their area by the code map, with no new features. The regression repair continues because it restores earlier behaviour.
- Lane-directed coordinator messages quoted above (at lines 228, 232, 241, 483, 521 and 571–586) are coordinator text, not operator statements.

> Coordinator 2026-10-25: after the regression repair is pushed, stop. One organization pass will follow. Follow AGENTS.md (rules now live there).

> Coordinator 2026-10-25 07:25: do not wait for P. Do these next, one commit each:
> 6. Move tools/whole_image and tools/binding_domains.py under tools/eval.
> 7. In kernel/kernel/ebpfos, merge task_views, function_views and file_views into one views module, and retire the handle-runtime parts (executor_root, component_graph, core, step_scope) that no current path or test uses. Use a kernel build, the KVM tests and the frozen lists; keep admission.c.
> 8. Update the paths in the code map and tools layout of the design supplement to the organized state (paths only).
> 9. Do the componentizer tests once P/STOP exists.
> When everything is done, write a final paragraph and create ORG/STOP.

> Coordinator 2026-10-25 06:25: WK matrix: old compiler/old image 174/200, new compiler/old image 157/200, new/new 0/200. Your repair gives 177/200 on the old image. The remaining loss is the new image or recipe. After your old-image check, find what in the rebuilt image blocks linking (configuration, BTF, entry reservation, recipe), restore it and verify on the 200-name sample with the new image. Then stop. ORG is now organizing tools/eval, guests, runtime and docs; it will not touch tools/componentizer until you stop.

> Coordinator 2026-10-25 08:25: P is not organizing tools/componentizer; item 9 stays yours once P/STOP exists.

> Coordinator 2026-10-25 08:25: do not organize tools/componentizer; ORG will do it after you stop. Keep restoring the census instead. The restored declaration catalog gave 80/200 on the rebuilt image (174/200 on the old image). The rebuilt image differs from the pre-eviction image in configuration, headers or BTF. Rebuild the image with the exact recipe of the pre-eviction image, or find the difference behind the 90 verifier refusals that pass on the old image. Target 174/200 on the rebuilt image, then the frozen lists. Then create P/STOP.

> Coordinator 2026-10-25 09:25: the canonical configuration did not change the 80/200, so the remaining 88 verifier stops come from what changed in the kernel tree or the compiler inputs since the pre-eviction image. Bisect the kernel submodule commits between the pre-eviction image pin and the current pin on the 88 stopped names (about five builds), name the commit, then fix or revert it under the revert rule. Then create P/STOP in the lanes directory (/workspaces/.agent-state/ebpfos-lanes/P/STOP).

## Coordinator 2026-10-26 01:25 — close the regression matrix

> Coordinator 2026-10-26 01:25: the regression cause is established (the missing declaration catalog, and bodies that relied on retired checks). Stop the regression matrix and keep its results as they are. Spend the compute on the census by tier, the change study and the baselines.

## Coordinator 2026-10-26 02:25 — finished-step commits

> Coordinator 2026-10-26 02:25: you made about 15 commits in the last hour, many of them progress-only. Commit STATUS at most once every 30 minutes, and commit only finished steps; no progress-only commits.

## Coordinator, 2026-10-27 19:25 — node-disk guard and reusable inputs

> Coordinator 2026-10-27 19:25: the node-disk guard removed scratch idle for 30 minutes to 6 hours while the node was short of space. That is how your inputs disappeared. It now removes only scratch idle for 12 to 24 hours. Rebuild what is missing. Keep inputs you will reuse (loaders, frozen inputs, prepared images) under /workspaces, which now has 86 GB free, and keep only regenerable caches in /var/tmp.

Coordinator actions, 2026-10-27:
- P stops translating new assembly into KOperations. Assembly sites with no existing KOperation call automatically generated native kfunc stubs, counted as native exceptions (operator, 2026-10-12).
- RT makes components first-class in the library and command, following the design. The function is the compile and verify unit; the component is the unit a user replaces.
- Aligning dyn link with eBPF (a bpf_link type, per-cgroup selection, standard tooling) is proposed to the operator as a design change.

## Coordinator, 2026-10-28 03:25: disk emergency

> Coordinator 2026-10-28 03:25, disk emergency: /workspaces has under 5 GB free. Delete your own raw outputs as soon as their analysis and CSV are pushed (AGENTS.md). Write no new outputs larger than 1 GB until the hourly check reports more than 30 GB free. P: results/p-native-whole-20261028 (14 GB) and p-native-order, p-callx. WK: results/wk-component-operations-network-image-20261028.
