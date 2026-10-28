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
| ORGT (temporary) | Complete: pytest discovery, LLVM lit/FileCheck and one `make test` / `make kvm-test`. Original audit: 23 compiler cases repaired, two obsolete tests deleted; nine host cases repaired, two obsolete subcases deleted. Full host: 2,197 passes; final guest target: seven real KVM passes, 17 prepared-input skips. The wider lit suite retains 42 failures (41 matching original-helper failures and one original timeout); no green full-suite claim. Frozen final-stage outputs retain zero losses. [Analysis](history/2026-10-27-orgt-compiler-tests.md), [final CSV](history/2026-10-27-orgt-results.csv). Temporary lane stops after publication. |
| ORGC | Temporary compiler tooling lane complete: [one compiler driver, area records and CSV](../experiments/orgc-compiler-driver-20261027/analysis.md). 81 frontends become libraries in 16 area commits; C++ passes unchanged. Frozen final-stage objects match for 3,388/3,707 old names, all 1,997 current and all 1,465 historical names; 319 saved earlier-stage failures stay explicit, zero changed outputs. No new KVM/admission claim. |
| ORGR (temporary) | Complete: [inventory, decisions and final CSV](../experiments/orgr-refusals-20261027/analysis.md). Removed the non-null predictor and scalar-only diagnostic refusal; 17,354 paired pass outputs and whole-image 20,965-name source-IR outputs match. The optional scalar gate excluded 17,518 signatures; active compile gain/loss is 0/0 after each deletion. Frozen 3,707/1,997 names retain 3,388/1,997 compilations, zero losses. The named Python audits are reports; the invalid-access report no longer imports a retired runner. Focused pytest controls pass; an existing writable-memory extent test fails identically before/after. No KVM/admission gain; unknown latent counts remain explicit. P keeps whole native functions and option C. Temporary lane stops after publication. |
| P | 1: [Field-typed callx and CSVs](../experiments/p-callx-20261027/analysis.md) measures all 2,205 original unresolved-target names: 0 to 1,782 compile; 385 assembly and 38 code-generation stops remain. All 299 previously compiled class roots and all 17,354 retained units preserve compilation, with zero losses; frozen controls retain 3,388/3,707, 1,997/1,997 and 1,465/1,465. Tier readback is 1,583 C and 199 C+D, all incomplete. Final paired KVM controls pass 28 load expectations, six fixture gains, 4,096 native/BPF comparisons and 64 pointer runs; each callx emits one plain indirect call. Kernel cfbe8e6e5 is pushed. Linux-function admissions and fresh whole-image early-C preparation remain unmeasured. Continue whole-function native coverage: [prior selection](../experiments/p-unblock-callers-20261027/native-selection/analysis.md) retains 15 current declarations, 1,990 proposals and 251 refusals; [all 48 affected callers](../experiments/p-unblock-callers-20261027/caller-replay/analysis.md) retain three body admissions. Then 4: large frames, x86 calling convention and the minimal owned-type BTF tag; then 6: complete A–D gain ordering and tiers. |
| U | 2 complete: [low-level native PoC/CSVs](../experiments/u-linking/low-level-20261027/analysis.md): four paths, six entries, twelve native objects, four link updates and sixteen passing workload phases; all original entries restore in KVM. Assembly stays native, with no new KOperation or call-path check. Now 4: the whole observed budget class has 83 roots; the initial 30-minute guest exports no verdicts, four exact baseline roots subsequently complete, and candidate loads are being isolated per guest. [Owned-scalar controls/CSV](../experiments/u-verifier/owned-scalar-20261027/analysis.md) pass all nineteen paired load expectations, with two fixture gains and zero losses. That kernel draft remains uncommitted: compiler-owned Linux type inventory and whole-image gain are pending. [Field-range intake/CSV](../experiments/u-verifier/field-range-intake-20261027/analysis.md) finds zero closed writer graphs in 4,328 fields, so no observed bound is activated; every writer and store still needs proof. Then 6: E, F, differential effects, and all 1,901 per-CPU failures counted in order as existing inline KOperation, stock typed `bpf_this_cpu_ptr`, or whole-function native. Prior [Wave38 results](../experiments/u-imports/wave38-20261027/analysis.md) stay dated and scoped; the joint post-A–D census remains pending. |
| RT | Components: [inode controller and CSVs](../experiments/rt-linking/component-inode-20261028/analysis.md) discover and load two inode methods through the existing libbpf object API and rt command. Two real KVM baselines pass all 58 controller checks/32 rows with 46 observed JIT calls, including new descriptors reopening retained inodes, but module retirement fails after 101 attempts with six references remaining after unmount. An unrelated live inode exposes whole selection-set retention after resolution. The generic matching-map owner repair is prepared in kernel/ebpfos/operations.c; its fresh image compile is stopped before linking while memory is below 6 GB, and has no repaired-kernel execution yet. Native oracle passes five checks/rows; file-table regression passes 53 checks/27 rows and 40 JIT calls. Eight host controls and exact discovery/frozen 3,707/1,997 names pass with zero losses. [Published per-object library](../experiments/rt-linking/component-tables-execution-20261028/analysis.md) stays available. Next: resume image and verify retirement, then native build/install, source/shared-type checks, owned layouts, nested tables, socket/scheduler and final inline/entry coverage. Zero replaceable Linux components and no new Linux-source admission. |
| V | 3: entry-replacement bpf_link over journals, native program type, cgroup selection, generated operations-table objects and bpftool; then 6 (migration epoch). [Global entry-link](../experiments/v-linking/entry-link-20261027/analysis.md) (`7cb2ec7ef`) replaces the journal ioctl/kfuncs and old fd epoch interface. [Cgroup selection](../experiments/v-linking/cgroup-entry-20261027/analysis.md) (`d895bd5f9`) removes public task-view kfuncs. [Generated operations maps and CSVs](../experiments/v-linking/operations-entry-20261027/analysis.md) (`deee9be2b`) add native-BTF-derived immutable tables, complete map-array create/update, global/cgroup object-creation selection, pin/reopen, detach and bpftool listing/dump; old private function/object-view constructors are removed. Final real KVM passes 188 operations, 196 global, 284 cgroup and 93 component checks in four successful guests out of eleven starts; every failure remains raw, including fixed-delay unload replaced by bounded recorded retirement. Nine native operations fixtures stay staged and two verified scalar methods grant no Linux-source admission. Ordinary method-bearing VAR metadata rises 12→3275, not a component-coverage result. Thirty-seven host controls and twelve frozen source-plan rows retain all names; the normalizer preserves present interfaces, while the framework changes 451 overlapping interface records (301 distinct functions) through explicit task/file/BPF type changes requiring rebuild. Completed F1/migration [frozen baseline](../experiments/v-linking/recovered-execution-20261027/analysis.md) stays separate. Next: owned-layout migration through BPF_LINK_UPDATE in CO-RE, side-table, epoch, refusal order; complete source-contract/co-running integration and component entry-point coverage (noinstr call sites) remain pending. [C interface](../runtime/link/entry_bpf.md). |
| WK | 0: ORGE’s guest package/evaluation command are published; ORGE/STOP remains absent and WK edits no protected product files. 5: [two further finished source batches/tier CSVs](../experiments/wk-compact-stream-next2-20261028/analysis.md) complete 768/768 requests in six 4-vCPU/4-GiB KVM guests, three at a time and 128 loads per boot: 191 independent-body admissions, no new entry checks. Guest phases 314.125/416.395 seconds; all 768 verdicts reuse. Independent raw/ELF/bound-local-permission readback and all 44 preparation artifacts match; reported early batches now cover 3,583 distinct roots. Source preparation continues with eight workers and saved stops are not retried; whole source/entry and frozen binding replay remain pending, full six-hour target missed, linker-state option disabled. 6: [network-enabled image/native controls and CSVs](../experiments/wk-component-network-20261027/analysis.md) finish one separate two-worker kernel build and one KVM guest with 25 passing native jobs; actual fair/ramfs/Unix stream table symbols are present. [Network-image scheduler baseline](../experiments/wk-component-network-sched-ext-20261027/analysis.md) passes 72 jobs/12 clean attach-restores/768 matching digests in two KVM guests using the same saved upstream policy; the reused controller’s copied build counter is corrected without another guest. [Explicit stream control](../experiments/wk-component-unix-stream-20261027/analysis.md) adds unix-stream to the shared userspace workload: five stream cases complete 19 bytes after a three-byte recvmsg and one extra read, five sequenced-packet cases retain 13 checks, and three other native controls pass. V operations maps and RT native descriptors now have fixture execution; automatic Linux source build/install and full source/shared-type/inline/entry checks still precede matched livepatch/eBPFOS component prices. STATUS adds only finished measurements; its fixed headline and completed source tier remain unchanged. |
| ORGE (temporary) | Complete: `python3 -m tools.eval` replaces 91 census and six baseline entry points; `tools/kvm_guest/` is one guest package. Two KVM transport controls match; saved 20,965 census records, failure clusters, counts and all frozen-list outputs retain zero additional losses. [Evaluation CSV](../experiments/org-20261027/evaluation/results.csv), [guest CSV](../experiments/org-20261027/guest/results.csv). Temporary lane stops after publication. |
