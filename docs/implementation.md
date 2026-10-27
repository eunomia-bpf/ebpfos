# Implementation TODO

The current work follows [the design's staged plan](design/README.md). Rules live in [AGENTS.md](../AGENTS.md); acceptance evidence lives in [acceptance-pocs.md](acceptance-pocs.md). Earlier phases and lane reports are preserved in [history](history/2026-10-25-implementation-before-organization.md).

## Goal

The minimal kernel that runs BusyBox, compiled automatically from unmodified
Linux source into verified eBPF components, boots and runs BusyBox with no
native kernel code except KOperations; then larger configurations.

## Headline

Two levels, both from the whole-image batch (lane WK,
`experiments/wk-whole-kernel/STATUS.md`): functions admitted on their own
out of the image's IR functions (the gradient), and closure-complete
functions (every member of the call closure admitted, no external native
dependency); then whether the kernel boots and runs BusyBox as eBPF.

## Priorities (ordered, 2026-10-27)

0. **Organization.** Design documents are supplemented and split (`docs/design/`). The code layout follows the code map: guest files go into one package and stale directories are removed. The operator's words are recorded verbatim. This list is current.
   - **One command per product, not scripts.** tools/ and runtime/ have 244 standalone script entry points outside the tests: 91 in the census alone, 20 in the compiler planner, 10 in the component linker. Each product exposes one command with subcommands and keeps the rest as library code:
     - the compiler driver (P; consolidated by ORGC);
     - the census and evaluation command (WK);
     - the linker library and command on libbpf (RT);
     - the guest package (WK).
     Experiment directories keep only config, CSV and analysis.
   - **Temporary lanes**, which stop themselves when their task is done:
     - ORGE: one census and evaluation command, and the guest package;
     - ORGC: complete (one compiler driver);
     - ORGD: `acceptance-pocs.md` rewritten as current claims, lessons merged, leftover experiment code slimmed;
     - ORGT: one test framework (pytest, LLVM lit, one `make test` and one `make kvm-test`), with obsolete tests deleted and the failing tests fixed or deleted, each with its reason recorded.
1. **Unblock callers.**
   - A function with an unlowerable construct stays native as a whole, and its callers compile against it (P).
   - Indirect calls stay indirect calls: LLVM BPF `callx`, the native call emitted unchanged by the JIT, and the field prototype checked by the verifier at load time (P; [design/compilation.md](design/compilation.md)).
2. **Low-level dyn-link PoC, now** (U): syscall entry, page fault, `__switch_to` and virtio-blk, relinked live with native versions in the eBPF link form. Assembly stays native, and no KOperation work is done.
3. **Dyn link in eBPF form** ([design/linking.md](design/linking.md)):
   - an entry-replacement bpf_link, the native program type, cgroup selection, generated operations-table objects and bpftool (V);
   - component discovery, and the library and command (RT, [design/components.md](design/components.md)).
   - Switch points are component entry points ([design/components.md](design/components.md)):
     - make every entry point switchable, using call-site switching for `noinstr` entry points (V);
     - draw component boundaries and entry points automatically, including callers that inline across components (RT);
     - report coverage as replaceable components and the functions they cover.
4. **LLVM and verifier.**
   - Frames over 512 bytes and the x86 calling convention, through the LLVM BPF backend, the JIT and the verifier (P).
   - Raised verifier budgets and field-range facts for loop bounds (U after the PoC; [design/verifier-scope.md](design/verifier-scope.md)).
   - Hybrid object access: one verifier rule treating owned-type objects as bounded regions for scalar fields (U), and the owned-type BTF tag emitted by the compiler (P) ([design/shared-data.md](design/shared-data.md)).
5. **Census after each step**, reported by tier (WK).
   - **Make it fast.** It currently takes 24 hours or more: compilation about 3 hours, verifier loads about 20 hours with preparation retries, entry checks about 4 hours.
     - Run three to four guests in parallel, within the memory rule; today it runs one.
     - Use larger batches per guest boot, with a persistent guest.
     - Reuse results for units whose inputs did not change, whether compile, verifier or entry results.
     - Record functions that fail the same way, rather than retrying them.

     Targets: a full census in under 6 hours, and an incremental one in under 2 hours.
6. **Then:**
   - land options A–D (P);
   - E, F and the differential check (U);
   - the migration epoch for owned types (V);
   - the `%gs` per-CPU class (U);
   - component evaluation against livepatch and sched_ext (WK).

## Lanes

| Lane | Current work (priority order, 2026-10-27) |
|---|---|
| ORGT (temporary) | Runtime/kernel framework pushed: 862 host passes and seven real KVM cases. Eval now has 904 host tests plus two additional pytest controls passing; obsolete subcases and repairs are recorded. Compiler/ownership lit validation and cleanup continue. [Runtime](history/2026-10-27-orgt-runtime-tests.md), [eval](history/2026-10-27-orgt-eval-tests.md). |
| ORGC | Temporary compiler tooling lane complete: [one compiler driver, area records and CSV](../experiments/orgc-compiler-driver-20261027/analysis.md). 81 frontends become libraries in 16 area commits; C++ passes unchanged. Frozen final-stage objects match for 3,388/3,707 old names, all 1,997 current and all 1,465 historical names; 319 saved earlier-stage failures stay explicit, zero changed outputs. No new KVM/admission claim. |
| ORGR (temporary) | Complete: [inventory, decisions and final CSV](../experiments/orgr-refusals-20261027/analysis.md). Removed the non-null predictor and scalar-only diagnostic refusal; 17,354 paired pass outputs and whole-image 20,965-name source-IR outputs match. The optional scalar gate excluded 17,518 signatures; active compile gain/loss is 0/0 after each deletion. Frozen 3,707/1,997 names retain 3,388/1,997 compilations, zero losses. The named Python audits are reports; the invalid-access report no longer imports a retired runner. Focused pytest controls pass; an existing writable-memory extent test fails identically before/after. No KVM/admission gain; unknown latent counts remain explicit. P keeps whole native functions and option C. Temporary lane stops after publication. |
| P | 1, then 4 (frames over 512 bytes and the x86 calling convention), then 6 (options A–D). [Whole-function native selection](../experiments/p-unblock-callers-20261027/native-selection/analysis.md) covers all 2,256 current assembly failures: 15 declared candidates, 1,990 further current-image registration proposals and 251 refusals; no registration or broad recipe is enabled. [All affected callers/CSV](../experiments/p-unblock-callers-20261027/caller-replay/results.csv): 48/48 compile in both arms, 44/48 prepare in both, and 88 real KVM loads gain three verified global bodies with zero losses; their tiers remain unrecorded, with no execution or entry-binding claim. Whole-image admission gain is unmeasured. Continue native coverage and field-prototype-checked callx, then priority 4. [Historical A–D recovery](../experiments/p-verifier-scope-20261026/current-source/scope-input-recovery/results.csv) still lacks 2,027 exact baseline/C/A/B paths; the current D draft gains zero and remains removed. |
| U | 2 complete: [low-level live native PoC and CSVs](../experiments/u-linking/low-level-20261027/analysis.md). Six entries cover syscall, page fault, context switch and virtio-blk; twelve native program objects, four entry links, four full updates and all sixteen native/version1/version2/restored workloads pass in KVM. Twelve decoded jump targets match and all six original entries restore exactly. Assembly stays native; no KOperation or call-path check is added. Versions are privileged unverified native exceptions, with zero new BPF-source admissions or performance claim. Four earlier guests fail before any entry change; all raw attempts remain explicit. Both frozen lists retain native cloning, zero losses. [Whole-image entry preparation](../experiments/u-linking/native-entry-preparation-20261027/analysis.md) separately gains 67 reservations, zero losses. Now priority 4: verifier budgets, proved field-range facts and the compiler-tagged owned-type bounded-scalar rule, retaining typed pointer/lifetime checks and reporting whole-image gain. Then priority 6: E, F, differential effects and the per-CPU class. Prior [Wave38 class results](../experiments/u-imports/wave38-20261027/analysis.md) remain dated and scoped; the joint post-A–D census is pending. |
| RT | Components: [configured Kbuild discovery and CSVs](../experiments/rt-linking/component-kbuild-20261027/analysis.md) adds 190 Kconfig groups over 629 source objects, covering 20,537 source identities (12,475 definitions/8,062 inline-only). All 89 GNU make evaluations succeed; all units match, including one generated vDSO unit; reader accounting has no unresolved objects. Generic native one-level composite expansion adds one covered function and loses none. Operations tables retain all prior members/entries/imports/bindings (369 instances, 2,164 functions); syscall groups remain 57/1,388. Actual compilation-unit inline holders refine 890 object member lists and reduce subsystem groups 114 to 86 while retaining all 34,170 identities. Both frozen lists retain all 3,707/1,997 names, zero losses. The library and rt command return identical 190 feature rows; 68 host tests/seven subtests pass, no skips. Zero KVM runs, new eBPF admissions or replaceable components. Next: complete owned types and final native inline/entry coverage; component BPF objects and the libbpf load/link/cgroup-or-object-bind/update/unlink interface. Per-process caller chains stay dropped. Prior [discovery](../experiments/rt-linking/component-discovery-20261027/analysis.md) and [proc-array execution](../experiments/rt-linking/proc-base-bindings-20261027/analysis.md) remain scoped baselines. |
| V | 3: entry-replacement bpf_link over journals, native program type, cgroup selection, generated operations-table objects and bpftool; then 6 (migration epoch). [Global entry-link step](../experiments/v-linking/entry-link-20261027/analysis.md) (`7cb2ec7ef`) replaces the journal ioctl/kfuncs and old exported fd epoch interface with program/link objects. [Cgroup attachment and CSVs](../experiments/v-linking/cgroup-entry-20261027/analysis.md) (`d895bd5f9`) add nearest-ancestor cgroup-v2 selection, complete-array update, child override, moves, fork/exec, pin/reopen, detach/final-close restoration, offline cleanup and bpftool cgroup IDs; eight old public task-view kfuncs are removed. Final real KVM passes 284 cgroup assertions with native/mixed/eBPF updates and an old sleeping return across publication; a separate global-link regression passes 196. Three successful guests out of six starts; all three original refusals remain raw. Five native objects stay staged and two ordinary verified fixture programs grant no Linux-source admission. Thirty-seven host source controls and twelve frozen source-plan rows pass with zero name losses; historical preparation gains predate this interface step. Completed F1/migration [frozen baseline](../experiments/v-linking/recovered-execution-20261027/analysis.md) stays separate. Next: generated operations-table objects and object-creation selection, source-contract integration, component entry-point coverage (noinstr call sites) and owned-layout migration through the new link. [C interface](../runtime/link/entry_bpf.md). |
| WK | 0: ORGE’s consolidated evaluation command and guest package are committed; ORGE/STOP is absent, so WK edits no protected product files. 5: [completed compact-table measurement/CSVs](../experiments/wk-compact-authority-20261027/analysis.md) uses the existing compact-field option on 384 uncached requests in three 4-vCPU/4-GiB guests, 128 loads per boot. All 384 records complete in a 274.252-second guest phase, and all 384 unchanged verdicts reuse in 7.411 seconds without a guest; the earlier 511 complete requests are skipped. Independent raw/ELF readback preserves all 384 bound common permissions, all local rows and all 44 preparation artifacts. Summed common-table input falls from 38.55 GB to 18.27 MB. Partial tiers: 25 empty-scope original body admissions and 108 original admissions with unrecorded tiers; no new entry check or whole-image count. The same 21,594-row source cohort continues preparation with eight host workers; recorded preparation stops are not retried. Its final verifier caller selects the measured compact-table option, three guests and existing content reuse at the preparation join. Full/incremental time targets, persistent input service and complete frozen/current entry results remain unestablished; STATUS is unchanged. The [prior shared-table control](../experiments/wk-parallel-loads-20261027/analysis.md) retains every initial failure and recovery. 6: [component intake/readiness CSVs](../experiments/wk-component-intake-20261027/analysis.md) has fair scheduler 42/53 defined members compiled, ramfs 15/15, and no socket component with CONFIG_NET=n. V’s kernel entry BPF link has landed on two fixture targets; component objects, contracts/type integration, operations-table bindings and Linux-source scale remain pending. Matched current-interface component prices are not yet measured. |
| ORGE (temporary) | Complete: `python3 -m tools.eval` replaces 91 census and six baseline entry points; `tools/kvm_guest/` is one guest package. Two KVM transport controls match; saved 20,965 census records, failure clusters, counts and all frozen-list outputs retain zero additional losses. [Evaluation CSV](../experiments/org-20261027/evaluation/results.csv), [guest CSV](../experiments/org-20261027/guest/results.csv). Temporary lane stops after publication. |
