> Historical snapshot before the October 28 documentation organization.
> Current guidance: [documentation index](../../docs/README.md). Original claims and evidence retain their dated scope.

# Implementation TODO

The current work follows [the design's staged plan](../../docs/design/README.md). Rules live in [AGENTS.md](../../AGENTS.md); acceptance evidence lives in [acceptance-pocs.md](../../docs/acceptance-pocs.md). Earlier phases and lane reports are preserved in [history](2026-10-25-implementation-before-organization.md).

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
1. **Whole kernel in eBPF form, now** (temporary lane ALLBPF, see [design/staged-plan.md](../../docs/design/staged-plan.md), Trusted eBPF tier):
   - the trusted load path;
   - every compiled function linked in place as eBPF through the existing link mechanism;
   - a workload run and a native comparison;
   - verified, trusted and native counts reported separately.

   Unblocking callers continues in parallel.
1c. **Formal work** (lane FORMAL, [design/consistency.md](../design/consistency.md), mixed-version safety):
   - local two-version obligations;
   - a composition theorem;
   - rollback availability;
   - mixed trust;
   - checkability.

   It is done in Lean, together with the paper under docs/paper/formal/.
1b. **Unblock callers.**
   - A function with an unlowerable construct stays native as a whole, and its callers compile against it (P).
   - Indirect calls stay indirect calls: LLVM BPF `callx`, the native call emitted unchanged by the JIT, and the field prototype checked by the verifier at load time (P; [design/compilation.md](../../docs/design/compilation.md)).
2. **Low-level dyn-link PoC, now** (U): syscall entry, page fault, `__switch_to` and virtio-blk, relinked live with native versions in the eBPF link form. Assembly stays native, and no KOperation work is done.
3. **Dyn link in eBPF form** ([design/linking.md](../../docs/design/linking.md)):
   - an entry-replacement bpf_link, the native program type, cgroup selection, generated operations-table objects and bpftool (V);
   - component discovery, and the library and command (RT, [design/components.md](../../docs/design/components.md)).
   - Switch points are component entry points ([design/components.md](../../docs/design/components.md)):
     - make every entry point switchable, using call-site switching for `noinstr` entry points (V);
     - draw component boundaries and entry points automatically, including callers that inline across components (RT);
     - report coverage as replaceable components and the functions they cover.
4. **LLVM and verifier.**
   - Frames over 512 bytes and the x86 calling convention, through the LLVM BPF backend, the JIT and the verifier (P).
   - Raised verifier budgets and field-range facts for loop bounds (U after the PoC; [design/verifier-scope.md](../../docs/design/verifier-scope.md)).
   - Hybrid object access: one verifier rule treating owned-type objects as bounded regions for scalar fields (U), and the owned-type BTF tag emitted by the compiler (P) ([design/shared-data.md](../../docs/design/shared-data.md)).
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
| RELWORK (temporary; finished) | Delivered [cited positioning](../../docs/related-work/positioning-2026-10-28.md), [99-entry CSV](../../docs/related-work/literature-2026-10-28.csv), [query log](../../docs/related-work/search-rounds-2026-10-28.csv), and [FORMAL draft](../paper/formal/related-work.md). Rounds 10–11 added nothing new. Reading: 89 partial, 8 abstract/record, 1 full paper, 1 full documentation page; artifacts not rerun. One local commit per round. Push blocked by dirty, diverged shared main; STOP follows final handoff outside repo. |
| FORMAL | [Lean model and proof status](../../formal/README.md): checked finite/infinite core consistency, bijective layout relocation, exact interleaved link recovery, scoped dependency ordering/coherence, joint system soundness and a tenant-scoped plugin instance. [Code/check map](../../formal/Instances/EBPFOS/README.md) marks unmet implementation obligations. Expanded running-system refinement, memory non-interference, local-predecessor composition, switch linearizability, rollback availability, mixed trust, general migration/draining, real-code evaluation and paper remain open. No kernel execution claim. |
| ORGT (temporary) | Complete: pytest discovery, LLVM lit/FileCheck and one `make test` / `make kvm-test`. Original audit: 23 compiler cases repaired, two obsolete tests deleted; nine host cases repaired, two obsolete subcases deleted. Full host: 2,197 passes; final guest target: seven real KVM passes, 17 prepared-input skips. The wider lit suite retains 42 failures (41 matching original-helper failures and one original timeout); no green full-suite claim. Frozen final-stage outputs retain zero losses. [Analysis](2026-10-27-orgt-compiler-tests.md), [final CSV](2026-10-27-orgt-results.csv). Temporary lane stops after publication. |
| ORGC | Temporary compiler tooling lane complete: [one compiler driver, area records and CSV](../experiments/organization/orgc-compiler-driver-20261027/analysis.md). 81 frontends become libraries in 16 area commits; C++ passes unchanged. Frozen final-stage objects match for 3,388/3,707 old names, all 1,997 current and all 1,465 historical names; 319 saved earlier-stage failures stay explicit, zero changed outputs. No new KVM/admission claim. |
| ORGR (temporary) | Complete: [inventory, decisions and final CSV](../experiments/organization/orgr-refusals-20261027/analysis.md). Removed the non-null predictor and scalar-only diagnostic refusal; 17,354 paired pass outputs and whole-image 20,965-name source-IR outputs match. The optional scalar gate excluded 17,518 signatures; active compile gain/loss is 0/0 after each deletion. Frozen 3,707/1,997 names retain 3,388/1,997 compilations, zero losses. The named Python audits are reports; the invalid-access report no longer imports a retired runner. Focused pytest controls pass; an existing writable-memory extent test fails identically before/after. No KVM/admission gain; unknown latent counts remain explicit. P keeps whole native functions and option C. Temporary lane stops after publication. |
| ALLBPF (temporary) | Trusted BPF load preparation, LLVM frame metadata and explicit tiers are under KVM test. V integration constraint: `function_contract.h:cell_callable` requires `func_info_aux[index].verified`, so trusted exports cannot use the unchanged entry path; the existing create path also refuses ftrace batches. V must make the tier eligible through its existing cold ABI contract and supply a whole-image transaction before ALLBPF can publish trusted entries. No false proof flags or journal changes are made. Saved census: 16,837 original bodies plus 517 helpers, separate from the requested 16,830 baseline. [Lane CSV](../../experiments/allbpf-20261028/results.csv). |
| P | 1: [Whole-function native C interfaces and CSVs](../../experiments/p-native-whole-20261028/analysis.md) retain all 1,989 added bodies with the C calling convention, restoring 415 fastcc entries. KVM registers 2,175 entries and passes fifteen load expectations, 8,192 fixture comparisons and 64 pointer runs. The complete affected-caller/frozen compiler union retains 6,437/6,829; new frozen losses are ten older and twenty current names, individually recorded. Routing remains opt-in: retained legacy C/A/B input and refreshed image metadata are diagnostic, and fresh early-C preparation and Linux caller admissions remain pending. Full baseline closure preparation continues separately. [Field-typed callx](../experiments/compiler/p-callx-20261027/analysis.md) retains its 1,782/2,205 compiler-class result and six KVM fixture gains. Then 4: large frames, x86 calling convention and the minimal owned-type BTF tag; then 6: complete A–D gain ordering and tiers. |
| CALLX (temporary) | Owns only indirect calls. LLVM 18.1.3 emits callx at generic/v1/v2/v3/v4 without a fork patch. Existing P field-prototype verifier/JIT support is retained. Replaying the exact 1,870-unit current refusal class (1,835 originals, 35 helpers), then Linux load preparation and both frozen lists; no duplicate whole-image census. [Backend CSV and current analysis](../experiments/pocs/callx-20261028/analysis.md). |
| PCPU (temporary) | Stopped by the operator; U lands the completed 1,901-root rule and frozen checks. The broader 2,011-unit comparison is interrupted with completed records and reusable inputs retained; no final gain is claimed for that cohort. Pointer-valued per-CPU source-use scans (2,458, then 2,484 including bound symbols/aliases) remain a separate intake. [Accepted U result/CSV](../../experiments/u-verifier/percpu-20261028/analysis.md). |
| U | 2 complete: [native low-level PoC/CSVs](../../experiments/u-linking/low-level-20261027/analysis.md), four paths/six entries, sixteen passing KVM workload phases and complete restoration. 4: [budget class/CSVs](../../experiments/u-verifier/budgets-20261028/analysis.md), 8M instructions/16,384 pending states, four causal body gains and five complete loads; one diagnostic-limited root remains explicit. [Owned-scalar controls](../../experiments/u-verifier/owned-scalar-20261027/analysis.md) remain a draft pending compiler-owned tags and Linux gain; [field-range intake](../../experiments/u-verifier/field-range-intake-20261027/analysis.md) has zero closed writer graphs among 4,328 fields. 6: [E rule/CSVs](../../experiments/u-verifier/protocol-rule-20261028/analysis.md) is pushed in kernel 12248cc4e: all 66 eligible roots attempted, 130 KVM loads, 50 causal body gains and 48 complete-load gains among 60 comparable pairs; every preparation/comparison exception remains explicit. Native progress is assumed; no BPF target executes. [F intake/CSV](../../experiments/u-verifier/type-authority-intake-20261028/analysis.md) finds no authority-first refusal among fourteen remaining E rejections and grants nothing new. [Differential/CSV](../../experiments/u-verifier/differential-20261028/analysis.md) passes all 132 final source-effect comparisons. [Completed per-CPU comparison/CSVs](../../experiments/u-verifier/percpu-20261028/analysis.md): 1,901 matched roots improve 0→1,790 compiled, split into 1,752 existing inline KOperation routes, 38 stock typed this_cpu_ptr routes and 111 whole-function native exceptions. Frozen old names improve 3,359→3,580/3,707 and current names retain 1,997/1,997, with zero compiler losses; 3,578 previously compiled units retain their instructions. These are compiler results, with no new verifier admission or execution claim. The production rule passes all 5,604 unit comparisons (5,570 identical assembly outputs and 34 full pipeline replays) and 27 assembly plus ten producer/storage controls; the assembly caller selects pointer-slot comparison while ordinary storage/authority callers keep full target-layout checking. No new verifier admission or execution is claimed. PCPU stops; its broader source-use intake stays separate. The low-level PoC is complete, so U returns to priority 4: owned-type compiler tags and closed writer facts remain missing. Joint post-A–D census, default E/F integration and final tiers remain pending. |
| RT | Components: update now selects a separate callback component with --migration-component and --migration-version-pin. [Lane CSV](../../experiments/rt-linking/results.csv): final isolated-source KVM passes 57 API/76 CLI checks over 256 objects and nine exact snapshots per run; oracle, wrong-component refusal, cancellation rollback, retained inverse, reversal, detach and unload pass. Each code/callback object has two entry programs and zero static members; native bodies and callbacks remain unverified. Five host controls pass; both frozen descriptor lists retain 3,707/1,997 names with zero losses. Entry-only IR packaging and its global/static counts remain published. Cross-program verifier/JIT sharing is unfinished. Next: source/shared-type and owned-layout checks, final inline/entry coverage, nested table and protocol/scheduler bindings. No kernel link, new Linux-source BPF admission or newly replaceable Linux component. |
| V | 3: [disjoint global table bindings and CSVs](../../experiments/v-linking/composition-20261028/analysis.md) compose immutable selections before publication, preserving unrelated maps across each link's update/detach/last close. Overlapping original VARs still refuse; no ordinary method-call work is added. Creation-time RCU acquisition takes only live references. Baseline 58 checks refuses a second independent link; ordinary/deferred-resolution controllers pass 272 each, mixed entry/table 304, and migration with unrelated pinned bindings 280+60. Four runs perform 64 updates each and 8,445,871 concurrent reader iterations without recorded errors. Independent fixture bindings improve 1 to 2; method coverage and Linux-component admission are unchanged. Twelve full snapshots over 256 scalar objects match, with native callbacks still unverified. Ten primary KVM successes pass 2,093 checks, including prior global/cgroup/mixed/operations and native oracle; three saved-output reader failures and a separate bpffs-cleanup fixture failure are retained and repaired, with three preliminary baselines separate. Frozen 3,707/1,997 source plans/native interfaces retain zero V losses. Multiple links within one cgroup, source/shared-type/ownership/layout-policy admission, core/indirect/mutable/NMI/ftrace completeness, dynamic/pointer populations, object/cgroup layouts and first-access migration remain pending. The ioctl journal remains removed. Raw retires after push; reusable inputs stay protected. [Prior entry coverage](../../experiments/v-linking/notrace-20261028/analysis.md). |
| WK | 0: ORGE’s guest package and evaluation command are published; ORGE/STOP remains absent, so protected product files stay with ORGE. 5: [lane run/tier/timing CSV](../../experiments/wk-whole-kernel/STATUS.csv) appends two finished batches (17/18), all 768 loads in six KVM guests, three at a time and 128 per boot: 186 original-body proofs (31 complete empty-scope, 155 unrecorded), plus one unrecorded helper. All 768 verdicts reuse; raw/ELF/permission readbacks and 44 preparation artifacts match. Guest phases take 364.318/676.217 seconds; the reported early union reaches 8,191 distinct roots. The dated 04:13:59 snapshot has 8,700 prepared objects, 4,293 dependency refusals, 451 command stops and 3,910 unfinished preparations among 17,354 compiled units; identical failures are not retried. [Individual verdicts](../../experiments/wk-whole-kernel/source-verdicts-20261027.csv) and [recorded preparation stops](../../experiments/wk-whole-kernel/source-preparation-stops-20261027.csv) are lane tables. Original preparation continues; finite batches 19/20 wait for sufficient new inputs before each boot. Source/closure/entry and frozen binding replay remain unfinished; the six-hour target is missed. Independent review corrects the prior-cohort E summary to 50 body gains and 48 complete-load gains: local_clock_noinstr and acpi_data_get_property still refuse complete loads. No new current-cohort E verdict or cross-image proof reuse follows. Earlier budget unknowns and the opt-in native-boundary losses remain explicit. 6: all three selected native component builds have retained first stops: ramfs imported non-C-call ABI, fair __do_trace_sched_util_est_cfs_tp source-entry ABI, Unix stream queue_oob source-entry ABI. No identical retry, module installation or component binding follows. [Native source preparations](../experiments/wk/wk-component-native-target-preparations-20261028/results.csv) and [ramfs IR](../experiments/wk/wk-component-native-call-abi-20261028/calls.csv) remain the evidence; source/shared-type, owned-layout and complete inline/entry integration still precede matched Linux component/livepatch prices. Native/sched_ext controls remain scoped, with reversed timing rankings and zero newly replaceable Linux components. The published disk cleanup reclaims 644,772,308 logical bytes while preserving reusable inputs and active census data. STATUS updates after more than fifty minutes, retaining its fixed headline/source tier and all 2,495 earlier rows. New runs append CSV data without per-step analyses. |
| ORGE (temporary) | Complete: `python3 -m tools.eval` replaces 91 census and six baseline entry points; `tools/kvm_guest/` is one guest package. Two KVM transport controls match; saved 20,965 census records, failure clusters, counts and all frozen-list outputs retain zero additional losses. [Evaluation CSV](../../experiments/org-20261027/evaluation/results.csv), [guest CSV](../../experiments/org-20261027/guest/results.csv). Temporary lane stops after publication. |
