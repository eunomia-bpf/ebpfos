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
| U | 2 complete: [low-level native PoC/CSVs](../experiments/u-linking/low-level-20261027/analysis.md): four paths, six entries, twelve native objects, four link updates and sixteen passing workload phases; all original entries restore in KVM. Assembly stays native, with no new KOperation or call-path check. Now 4: the whole observed budget class has 83 roots; the initial 30-minute guest exports no verdicts, four exact baseline roots subsequently complete, and candidate loads are being isolated per guest. [Owned-scalar controls/CSV](../experiments/u-verifier/owned-scalar-20261027/analysis.md) pass all nineteen paired load expectations, with two fixture gains and zero losses. That kernel draft remains uncommitted: compiler-owned Linux type inventory and whole-image gain are pending. [Field-range intake/CSV](../experiments/u-verifier/field-range-intake-20261027/analysis.md) finds zero closed writer graphs in 4,328 fields, so no observed bound is activated; every writer and store still needs proof. Then 6: E, F, differential effects, and all 1,901 per-CPU failures counted in order as existing inline KOperation, stock typed `bpf_this_cpu_ptr`, or whole-function native. Prior [Wave38 results](../experiments/u-imports/wave38-20261027/analysis.md) stay dated and scoped; the joint post-A–D census remains pending. |
| RT | Components: [per-object client preparation, blocker and CSVs](../experiments/rt-linking/component-tables-20261027/analysis.md) prepares BPF-object operations-map declarations, native BTF/VAR/slot resolution, complete map arrays, shared version pin/reopen and object/cgroup creation selection through the same library and rt command. Source discovery finds both file-method slots; 13 host controls pass and fresh frozen lists/catalog stay exact (3,707/1,997 names), zero losses. Two new-image KVM starts stop before the library: module insertion EINVAL, with captured kernel DATASEC Invalid offset and module-BTF -22. Published e1ad80cf lacks the required operations UAPI, so client/libbpf changes remain uncommitted; this step publishes evidence only. New inspection exposed E2BIG on old images from a nonzero zero-length pointer; after repair, global/cgroup regressions pass 93/55 checks and 70/30 JIT calls. All failures remain raw. Next: repair/publish V operations kernel dependency, rebuild the fixture and execute the prepared object lifetime test, then publish the client; native descriptors, source/shared-type checks, owned layouts and final native inline/entry coverage remain. Zero new Linux-source admissions or replaceable Linux components. |
| V | 3: entry-replacement bpf_link over journals, native program type, cgroup selection, generated operations-table objects and bpftool; then 6 (migration epoch). [Global entry-link step](../experiments/v-linking/entry-link-20261027/analysis.md) (`7cb2ec7ef`) replaces the journal ioctl/kfuncs and old exported fd epoch interface with program/link objects. [Cgroup attachment and CSVs](../experiments/v-linking/cgroup-entry-20261027/analysis.md) (`d895bd5f9`) add nearest-ancestor cgroup-v2 selection, complete-array update, child override, moves, fork/exec, pin/reopen, detach/final-close restoration, offline cleanup and bpftool cgroup IDs; eight old public task-view kfuncs are removed. Final real KVM passes 284 cgroup assertions with native/mixed/eBPF updates and an old sleeping return across publication; a separate global-link regression passes 196. Three successful guests out of six starts; all three original refusals remain raw. Five native objects stay staged and two ordinary verified fixture programs grant no Linux-source admission. Thirty-seven host source controls and twelve frozen source-plan rows pass with zero name losses; historical preparation gains predate this interface step. Completed F1/migration [frozen baseline](../experiments/v-linking/recovered-execution-20261027/analysis.md) stays separate. Next: generated operations-table objects and object-creation selection, source-contract integration, component entry-point coverage (noinstr call sites) and owned-layout migration through the new link. [C interface](../runtime/link/entry_bpf.md). |
| WK | 0: ORGE’s guest package/evaluation command are committed; ORGE/STOP is absent, so WK edits no protected product files. 5: [another completed 384-request batch and tier CSVs](../experiments/wk-compact-authority-next-20261027/analysis.md) runs three 4-vCPU/4-GiB guests, 128 loads per boot: 384/384 complete, 123 own-body admissions (24 empty-scope originals, 98 unrecorded originals, one unrecorded helper), 243.597-second guest phase; all 384 verdicts reuse in 12.937 seconds. Raw verdicts, all ELF hashes, bound/local permissions and 44 preparation artifacts pass independent readback; the three reported early batches cover 1,279 distinct roots. Source preparation continues with eight workers and saved stops are not retried; whole source/entry results remain pending and the six-hour full target is missed. [Finished linker-state control](../experiments/wk-linker-state-control-20261027/analysis.md) measures eight paired preparations at 388.698/151.742 seconds disabled/enabled, preserving code/types and all three-arm verdicts; changed metadata cases stop before verification, so the option remains disabled and no compiler/framework change is accepted. 6: [native component controls and configured-catalog CSVs](../experiments/wk-component-controls-20261027/analysis.md) pass five ramfs, five scheduler-policy and five context-switch workloads in real KVM. Socket calls report ENOSYS with CONFIG_NET=n. Fair remains 143 identities/24 entries; Kbuild ramfs grows to 40 identities/1,125 entries through inline holders, not new bindings. Matched livepatch/sched_ext component measurements remain pending Linux-source integration/configuration. STATUS is unchanged. |
| ORGE (temporary) | Complete: `python3 -m tools.eval` replaces 91 census and six baseline entry points; `tools/kvm_guest/` is one guest package. Two KVM transport controls match; saved 20,965 census records, failure clusters, counts and all frozen-list outputs retain zero additional losses. [Evaluation CSV](../experiments/org-20261027/evaluation/results.csv), [guest CSV](../experiments/org-20261027/guest/results.csv). Temporary lane stops after publication. |
