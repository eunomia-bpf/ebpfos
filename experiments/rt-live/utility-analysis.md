# Merge ready scheduler arrivals without losing existing bindings

**Functions linked in place:200 together, including158 kernel/sched and42
across11 other source modules.** This retains every entry from RT's prior185,
adds SCH's ten published arrivals, and links five more scheduler originals:
`account_process_tick`, `complete_all`, `complete_with_flags`,
`cpufreq_this_cpu_can_update` and `swake_up_one`.
[Module counts](../../archive/experiments/rt-live/utility-data/modules.csv), [every binding](../../archive/experiments/rt-live/utility-data/functions.csv).
Canonical BusyBox membership is56/1,012; this is membership of the bound set,
not an execution-hit or replacement-coverage measurement.

Raw: `results/rt-sched-utility-20261016-01/`. Five owned four-CPU/2GB KVM
boots comprise one separate native oracle, an initial positive/failure pair,
and the final merged positive/failure pair. The final pair reuses that
completed native oracle; it does not claim another native boot. The unchanged
workload exercises fork/files/console/signals, round-robin workers and CPU
hotplug. No whole-image batch, new timing study, kernel change, KOperation,
verifier rule or budget increase. The borrowed image still has its historical
2,048-subprogram cap; this is not upstream256-budget image evidence.

The scheduler source input is WK's completed
[062409Z scoped admission report](../../archive/history/wk-runs/wk-sched-compiler-refresh-20261016T062409Z/analysis.md):
compiler `fab7fa73a`,271 own-body admissions. Selection takes every retained
own-admitted input not already in SCH's192-entry handoff and outside the
core/fair/rt/deadline files SCH is actively extending:41 candidates across16
remaining source files. Seven emit; five load/link and two refuse. All34
preparation refusals and both loader refusals stay native.
[Exact candidates/stops](../../archive/experiments/rt-live/utility-data/candidates.csv). WK's source archive,
selected units, field authority and image identity are retained in
`source-inputs.zip`; they are typed derived inputs, not newly compiled
canonical source.

The temporary WK native/NULL plugin binaries had retired. The consumer
rebuilds the generic current native-boundary pass and V's existing checked
NULL-use pass, retaining the actual compiler dependency bundle and binary
identities in `compiler-source.zip` and `compiler-identities.json.gz`.
The other installed RT tools, typed global lowering and execution images
remain those of the preceding RT steps. This does not claim that the rebuilt
consumer plugins have WK's old compiler identity. Rebuilding both plugins from
the retained dependency snapshot produces byte-identical binaries
(`compiler-reproduction.json.gz`). Late explicit NULL checks
retain their existing terminal failure behavior and create no type, trust,
lifetime, extent or write authority. In particular, the previously refused
accounting caller now loads with its actual private compiled
`account_system_time` / `account_guest_time` closure; no metadata-only pointer
promotion or private map replaces Linux objects.

The initial run passes197 entries, but inspection finds that SCH's handoff
was forked before `internal_add_timer` joined RT: its192 rows omit that prior
binding. The initial run is retained as a bounded diagnostic, not the final
headline. [Initial receipts](../../archive/experiments/rt-live/utility-initial-data/arms.csv).
The generic `ondemand_merge.py` now unions ready arrivals into the resident
snapshot, retaining resident objects on repeated names and publishing the
result atomically. It adds no source-function cases. Explicit replacement
versions remain the controller's checked version-pair operation. Merging
RT185, SCH core192 and published fair194 yields195 unique resident entries;
the seven ready proposals then produce202 candidates and200 actual links.
[Merge receipts](../../archive/experiments/rt-live/utility-data/merges.csv). All newly successful candidates
publish together in one arrival journal while the195-entry journal remains
installed. Failure rolls back journals in reverse order.

Final positive and forced-failure guests each independently load/link200,
update both journals, and restore200. Both have two load refusals, zero cold
link failures and zero controller errors. All3,170 byte/target observations
pass, including invalid-wave preservation, both versions, normal restoration
and forced workload-failure rollback. [Arms](../../archive/experiments/rt-live/utility-data/arms.csv),
[journals](../../archive/experiments/rt-live/utility-data/journals.csv), [entry bytes](../../archive/experiments/rt-live/utility-data/entry-bytes.csv),
[progress](../../archive/experiments/rt-live/utility-data/progress.csv). Native has two complete blocks;
positive26, including two marked with the final200 cohort; failure21 plus25
partial bytes. Every complete body equals native; the partial tail receives
no complete-block credit. [Workload comparison](../../archive/experiments/rt-live/utility-data/workload.csv).

`ondemand_collect.py` extracts these checks/counts for arbitrary scoped ready
sets and retains each newly linked ELF, owner table and final IR under
`artifacts/`. `current-functions.json.gz` combines those five artifacts with
the195 residents for the next RT/SCH switch. It distinguishes preparation and
load failures from individual source differentials. Per-function execution
hits, return/state differentials, failed individual differentials and per-call
median/tail costs remain **unmeasured**. Blank cost columns and zero new timing
samples are deliberate; workload equality is not a per-function proof.

`ondemand_code.py` dumps the actual loaded JIT bodies and their compiled/native
callees, matching native bodies and complete disassemblies for68 aligned
native call sites. It records842 instructions, not timed executions.
[All instructions](../../archive/experiments/rt-live/utility-data/instructions.csv), [calls](../../archive/experiments/rt-live/utility-data/calls.csv),
[native caller edges](../../archive/experiments/rt-live/utility-data/native-callers.csv). Generated read helpers
have no native symbol; their absent native body is not zero-cost native code.

| Newly linked original | JIT instructions / bytes | Native instructions / bytes |
|---|---:|---:|
| account_process_tick |102 /410|27 /129|
| complete_all |53 /175|26 /83|
| complete_with_flags |37 /103|27 /75|
| cpufreq_this_cpu_can_update |63 /225|16 /59|
| swake_up_one |25 /70|15 /47|

[All root/callee extents](../../archive/experiments/rt-live/utility-data/code-counts.csv). The accounting JIT
uses a direct E8 call into its compiled accounting provider, not BPF program
invocation. Native accounting uses different inlining, so the root instruction
count difference alone is not a count of excess executed instructions.
The frequency-policy path has two generated read callees (106/421 and22/70)
and additional protected address reads; its native body uses direct loads.
`complete_all` retains the source loop's existing checked progress sequence and
conditional `arch_bpf_timed_may_goto` call. Neither mechanism is activation
bookkeeping. No added lock, atomic, lookup, version test, ticket or counter
runs on the function-entry binding path: an existing native caller reaches
one five-byte entry JMP directly to the compiled C body.

The smaller `swake_up_one` gives an exact ten-instruction static excess:
four JIT padding/frame/second-entry-marker instructions, three checked NULL
comparison/branch/trap instructions, one argument-register copy, and two
frame/non-tail-return instructions. [Every extra instruction and origin](../../archive/experiments/rt-live/utility-data/swake-extra-instructions.csv).
Its native final unlock is a tail jump; compiled uses a direct call followed
by its return. These remain compiler/stock-JIT work; this step does not claim
to remove them or reach native cost. The checks are preserved. There is no
aligned direct native caller for the frequency predicate in this scan;
possible indirect reach is not a measured execution hit.

Remaining handoffs: U/P retain ten source-instruction binding mismatches,
two changed native prototypes and one cpufreq_policy storage-type mismatch;
U retains the actual cpu_util native source-ABI refusal; RT/P retain ten
no-trace-site entries and six retired init-text entries; U/V retain
get_avenrun's emitted argument contract and cpupri_find's entry conversion.
One missing compiled initialization dependency and one absent original/native
entry also remain. Loader refusals are the actual pointer-result limit for
`pick_task_stop` and nominal rq pointer-to-pointer contract for
`set_next_task_idle`. Raw logs remain; none gets native-fallback admission
credit. These class counts sum34 preparation refusals plus two load refusals.

The initial launch used a wrong compiled-image path and stopped before the
compiled guest booted; the corrected path is `arch/x86/boot/bzImage`.
`initial-run-command.json.gz` retains that host error separately. No missing
image launch receives KVM credit. Existing stop-machine/direct-binding policy
is unchanged; older graphs stay held for suspended frames. Entry rollback
neither reverses source effects nor proves full scheduler-stack quiescence,
physical code retirement or layout migration. Dependent compiled graphs still
need relinking when an imported provider changes.

After the analysis/extracts above were pushed, retire **408,507,550 logical
bytes across8,455 files**: the finished utility build subtree, preceding
published C-import raw tree and duplicate initial197 compiled/failure raw.
[Removal record](../../archive/experiments/rt-live/utility-data/retirement.csv). Keep the final200 KVM pair and
separate native oracle, actual JIT/caller dumps, final200 artifact manifest,
five retained new artifact triples, compiler source/binaries/reproduction
receipts, selected source archive and refused-input handoff archive. Initial197
CSVs remain committed; its deleted raw is not reused for a new claim. All200
ELF/field/final-IR inputs still exist. Two RT build roots remain for the active
cohort, borrowed SDK/provider and images; shared workstream builds and the retained
U/V forwarding-refusal handoff are untouched.

The following [224-entry combined switch](union-analysis.md) keeps every200
binding from this step and adds24 completed scheduler arrivals. After both
analyses/CSV sets were pushed, this step's remaining KVM/initial-KVM/code bulk
raw was retired. Its five active artifact triples, compiler/source/refusal
handoffs and publication records remain; the224 step retains the current
separate-native, normal/forced KVM and actual JIT/caller evidence.
