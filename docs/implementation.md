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
| ORGT (temporary) | Runtime/kernel test framework verified: 862 host passes, lit/FileCheck and seven real KVM cases; 26 obsolete/replaced paths recorded. Compiler/eval test cleanup follows after both ORGC and ORGE STOP files. [Record](history/2026-10-27-orgt-runtime-tests.md). |
| ORGC | Temporary compiler tooling lane complete: [one compiler driver, area records and CSV](../experiments/orgc-compiler-driver-20261027/analysis.md). 81 frontends become libraries in 16 area commits; C++ passes unchanged. Frozen final-stage objects match for 3,388/3,707 old names, all 1,997 current and all 1,465 historical names; 319 saved earlier-stage failures stay explicit, zero changed outputs. No new KVM/admission claim. |
| ORGR (temporary) | Complete: [inventory, decisions and final CSV](../experiments/orgr-refusals-20261027/analysis.md). Removed the non-null predictor and scalar-only diagnostic refusal; 17,354 paired pass outputs and whole-image 20,965-name source-IR outputs match. The optional scalar gate excluded 17,518 signatures; active compile gain/loss is 0/0 after each deletion. Frozen 3,707/1,997 names retain 3,388/1,997 compilations, zero losses. The named Python audits are reports; the invalid-access report no longer imports a retired runner. Focused pytest controls pass; an existing writable-memory extent test fails identically before/after. No KVM/admission gain; unknown latent counts remain explicit. P keeps whole native functions and option C. Temporary lane stops after publication. |
| P | 1, then 4 (LLVM BPF backend, JIT and verifier support for frames over 512 bytes and for the x86 calling convention), then 6 (options A–D). [Historical input recovery](../experiments/p-verifier-scope-20261026/current-source/scope-input-recovery/results.csv) restores 21,750 exact unit paths; baseline/C/A/B still lack 845/845/115/222 inputs, blocking a complete historical D rescan. The independently retained current WK population is available. [Current D draft measurement](../experiments/p-verifier-scope-20261026/current-source/current-context-inventory/results.csv) covers all 17,354 current compiled functions: zero new D observations or complete tiers, 1,950 observed D functions and 542 complete empty tiers retained; the draft is removed. Non-integer interfaces (14,165) are the largest remaining scope-record class; current admissions and bindings remain pending in WK. |
| U | 2 (low-level PoC), then 4 (verifier budgets and field-range facts), then 6 (E, F, differential check, per-CPU). Latest recorded work: [Wave38 four paragraphs and CSVs](../experiments/u-imports/wave38-20261027/analysis.md): completes the 66 source-eligible functions of the historical 133-function WK own-body loop/work failure class, leaving 67 unsupported source classifications uncovered. All 264 compilations/preparations succeed; 132 full instruction and permission pairs match. The unchanged generic E rule is used by all 66 candidate tagged roots: 59 conditional independent-body gains and 55 complete loads, zero paired losses; all prior corrected ten roots/nine loads reproduce. These are class results, not composed post-A–D whole-image acceptance, termination proofs, complete source closures or final tiers. Thirty gains lie in the old 3,707-name list and none in the current 1,997; neither full binding list is replayed. Remaining load failures are pointer provenance five, return ABI three, callee loops two and bounds one. No new authority refusal, F request or grant arises; wave37 F results remain dated, with eight permission refusals cleared but zero admissions. All 132 final source-effects comparisons allow after three original-callee retries; all 138 actual checker calls retain the three initial interface refusals. Two real KVM guests yield 264 requests/327 attempt records, including 63 log-capacity retries, with every final log complete and all raw verdicts reproduced. No target body execution, binding, default, rule, budget or headline changes. The coordinator explains deleted scratch inputs; all 44 exact compiler artifacts, selected prepared inputs, checker and exact images now have regular bytes under /workspaces, with the separate reader recovered from retained source. Historical A–D tables and the mandatory ftrace_test_record correction loss stay explicit; the sole joint census remains pending. Next: consume the completed joint census to rank the post-option E/F classes and measure whole-image gain. |
| RT | Components: [configured Kbuild discovery and CSVs](../experiments/rt-linking/component-kbuild-20261027/analysis.md) adds 190 Kconfig groups over 629 source objects, covering 20,537 source identities (12,475 definitions/8,062 inline-only). All 89 GNU make evaluations succeed; all units match, including one generated vDSO unit; reader accounting has no unresolved objects. Generic native one-level composite expansion adds one covered function and loses none. Operations tables retain all prior members/entries/imports/bindings (369 instances, 2,164 functions); syscall groups remain 57/1,388. Actual compilation-unit inline holders refine 890 object member lists and reduce subsystem groups 114 to 86 while retaining all 34,170 identities. Both frozen lists retain all 3,707/1,997 names, zero losses. The library and rt command return identical 190 feature rows; 68 host tests/seven subtests pass, no skips. Zero KVM runs, new eBPF admissions or replaceable components. Next: complete owned types and final native inline/entry coverage; component BPF objects and the libbpf load/link/cgroup-or-object-bind/update/unlink interface. Per-process caller chains stay dropped. Prior [discovery](../experiments/rt-linking/component-discovery-20261027/analysis.md) and [proc-array execution](../experiments/rt-linking/proc-base-bindings-20261027/analysis.md) remain scoped baselines. |
| V | 3: entry-replacement bpf_link over journals, native program type, cgroup selection, generated operations-table objects and bpftool; then 6 (migration epoch). Latest frozen ioctl-journal baseline: Dyn link: [restored frozen inputs and three CSVs](../experiments/v-linking/recovered-execution-20261027/analysis.md) recovers thirteen executable inputs/five images from accepted replay archives, with no build. Fresh F1 supplies all 14,635 selections/44,088 native bindings: 32 switches/restores, 1,454,904 entry states and 33 native matches under 919 pressure rounds. Stock traces retain 40,786,982/40,786,982 entries (0 overwritten), observing 1,956 source bodies; full invocation remains unproven. Migration passes 256 cycles/768 transitions for one private object: 84,230 assertions, 44,770,758 getter iterations and 256 exact undos. Task transition passes 2,048 tasks sharing one changed wait4 unit: 6,144 transitions, 63,518 assertions and 14,346 stacks. All six KVM guests pass first attempt; memory starts meet 6 GB, twenty-six host controls and twelve frozen source plans pass with zero losses. A new compressed input bundle retains all 21 execution input files with exact member readback. No product/reader/workload/compiler/kernel change or new Linux binding/eBPF admission. Native staged exceptions; general layouts, active Intel hardware, public/indirect routes, ACPI namespace, full invocation and isolated per-call baselines remain open. The new bpf_link/cgroup/bpftool interface remains pending. |
| WK | The [completed reusable-input retention/CSVs](../experiments/wk-reusable-inputs-20261027/analysis.md) follows AGENTS d202c0780d: all 17,354 emitted units and 17,354 source objects are regular workspace files with 5,423,595,409 identical bytes. Sixty-three fixed inputs retain the 44 loaders/compiler artifacts, prepared IR, three frozen lists, C interface module and nine entry tools; all 3,992 captured entry-source files also remain on the workspace volume, with generated cache on the node. Independent readback matches every input and preserves STATUS. The waiting entry successor selects these retained inputs and the captured scope formatter. The same source cohort continues preparation with eight host workers from 392 ready objects and sixteen recorded failures, retaining all 21,594 compiler rows; current source loads and full frozen/current entry replay remain pending. No program-byte, compiler/framework-source or STATUS change is committed in this storage step. 0 (guest files into one package; one census and evaluation command replacing the 91 census scripts), 5 (census by tier after each step), then 6 (component evaluation). |
| ORGE (temporary) | Complete: `python3 -m tools.eval` replaces 91 census and six baseline entry points; `tools/kvm_guest/` is one guest package. Two KVM transport controls match; saved 20,965 census records, failure clusters, counts and all frozen-list outputs retain zero additional losses. [Evaluation CSV](../experiments/org-20261027/evaluation/results.csv), [guest CSV](../experiments/org-20261027/guest/results.csv). Temporary lane stops after publication. |
