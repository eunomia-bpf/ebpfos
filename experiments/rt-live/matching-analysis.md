# Expanded entry preparation in a consistent L1 image

**13 functions execute both versions at their real Linux entries, including
two scheduler functions; zero bounded differentials fail.** 79 entry objects
verify and 76 publish/switch. Peak simultaneous replacement is one. 63 published
entries receive no calls. This round increases preparation coverage and repairs
the execution image; it does not establish the maintainer's simultaneous batch
or direct-call target. The preceding image exercised 17 functions/four scheduler
entries. [Execution changes](../../archive/experiments/rt-live/matching-data/execution-change.csv) retain the four
losses here: two verifier refusals, one stale instruction binding and one
published timer entry without calls. Inputs and execution images differ.

[Counts](../../archive/experiments/rt-live/matching-data/counts.csv), [per-function outcomes](../../archive/experiments/rt-live/matching-data/functions.csv),
[scope coverage](../../archive/experiments/rt-live/matching-data/scope-coverage.csv),
[preparation stops](../../archive/experiments/rt-live/matching-data/first-stops.csv),
[load stops](../../archive/experiments/rt-live/matching-data/admission-stops.csv),
[owned source artifacts](../../archive/experiments/rt-live/matching-data/source-inputs.csv),
[call costs](../../archive/experiments/rt-live/matching-data/costs.csv), [call distributions](../../archive/experiments/rt-live/matching-data/calls.csv),
[protocol checks](../../archive/experiments/rt-live/matching-data/protocols.csv), [requests](../../archive/experiments/rt-live/matching-data/operations.csv),
[guests](../../archive/experiments/rt-live/matching-data/guest-identity.csv),
[counterexamples](../../archive/experiments/rt-live/matching-data/counterexamples.csv),
[native dependencies](../../archive/experiments/rt-live/matching-data/native-dependencies.csv) and
[runner checks](../../archive/experiments/rt-live/matching-data/orchestration-checks.csv) retain the evidence.

The input is the earlier union of WK's 139 admitted scheduler names and
98 BusyBox names, 232 distinct names. Scheduler module membership also includes
three BusyBox-table names, hence 142 module members in the general counts.
All 139 selected scheduler intermediates are now retained compressed from
WK's compiler refresh, alongside the earlier 96 artifacts. Their union has
227 available members; five selected BusyBox intermediates remain unavailable.
The later refresh itself admits 135 scheduler bodies: retaining its compiled
artifacts for the earlier 139-name request does not establish 139 fresh
admissions. Every entry faces fresh checks here. No whole-image eBPF batch ran.

The generic adapter emits 132 objects, 87 from the scheduler table. 73 other
members retain instruction-binding refusals; ABI/layout/storage refusals and
five missing artifacts remain explicit. Existing numeric instruction descriptors
must still name the actual execution-image primitive. The new guard includes
LLVM call-branch instructions and their existing protected-call metadata;
unknown assembly receives no execution permission. There is no new KOperation
or bytecode transformation. 66 host ABI/report controls pass, including an
unbound assembly branch and 64 erased initializer names.

The scheduler table contributes 62 fresh entry admissions. 42 of these are
Linux's empty tracing callback stubs; none receives calls in this workload.
They are original source functions, but their load count does not demonstrate
scheduler policy execution. No test calls are manufactured to increase the
headline. Three verified entries retain EBUSY at publication: _find_last_bit,
rt_task_fits_capacity and sched_clock_stable. All remaining 76 versions publish,
update and remove; only the 13 executing entries receive source differential
credit. Existing kernel callers run the same file/process/signal/arithmetic
BusyBox workload in four phases, including restoration after removal. 1,678
ownership/accounting checks pass. Counted windows contain 50,184 program calls,
including controller and background work.

The L1 preparation exposed two independent defects. WK's native execution image
could compile more entry adapters but lacked the current replacement/update
substrate: its initial 64-object preflight has 59 EINVAL loads with empty
verifier logs and five object-open failures. A first combined image rebuilt
four BPF objects and booted, then faulted on the first manager load in
bpf_compute_scc: its graph-analysis object used an older bpf_verifier_env layout.
All 132 controllers in that guest exit137 without result tables. That guest
supplies no admission or execution count.

The repaired builder freezes kernel source at
5b36c7cb799a421fd7c2fac6aa1bea7b86aa16d6, remaps saved native include paths, and
computes affected native objects from saved header dependencies. 321 owners
name changed headers. The final image uses 320 explicit native replacements
plus two registration objects regenerated from the selected declaration list.
The latter retains all required argument, alias, size and prototype records:
153 rows for 108 registrations. The original preparation subset lacked only
three prototype-capture rows; its argument contracts were not removed. Passing
an unrelated full declaration list first exposed unavailable generated native
wrappers, so the final subset retains the complete original records for the
required registrations. Other native objects remain linked in place. No
canonical IR, BTF or image is copied; no verifier rule or limit is changed.

Other preparation failures remain compressed: missing frozen relative headers,
an ambiguous short archive-member suffix, and a borrowed initializer name that
became invalid UTF-8 after deletion. The source reader now retains malformed
reports as explicit failures and proceeds to independent members. The current
common importer already owns that third name; the retained compiler header
receives the same correction. The actual original bad-report generator and
the later reproducer are recorded separately. The final native image builds
and both load and execution guests complete without a kernel fault.

The runner selects every fresh entry admission by default and bounds each
execution guest to 20 members. All 79 are tested across four separate native /
compiled pairs; each function still activates alone. Two one-member load guests
also reproduce the full-cohort outcomes and exercise the chunked load runner.
A guest kernel fault stops crediting that slice, while preserving its raw output.

Thirteen entries have native/compiled timing samples, with BPF run statistics
disabled in the steady-version phase. **None establishes the new same-TSC
cost requirement.** All13 executing functions are in chunk0, whose native
guest ends on HPET and compiled guest on TSC. The earlier text incorrectly
stated that both arms selected HPET. These timekeeping endpoints alone do
not identify the function-graph clock, which uses sched_clock; they do not
by themselves invalidate the instrumented durations. The run did not retain
a same-TSC contract for both observation paths, so `cost_established=0`
means unestablished for that requested cost comparison. Raw medians/tails
and the +270 ns instrumented aggregate remain in
[the observations](../../archive/experiments/rt-live/matching-data/unestablished-cost-distribution.csv).
tracefs_d_revalidate has only one sample per arm, from observer boundaries.
The shared host was not CPU-isolated.

All eight execution guests have four CPUs/1 GiB and use the same Linux7.1.8 #6
L1 image, SHA256
4da1eb99f71584a51832174fd788cd3179e04f9f720bcdfeef86e9c233add061.
Clock-source choice differs despite the same image. The six remaining guests
end on HPET, but none adds an executing-function timing pair. Function-graph
observation and ordinary BPF trampoline context/RCU/migration/recursion work
remain. The 76 successful switch requests
have median363.665 ms, range259.833..419.475 ms, including transport and grace
periods. Requests run while a workload child is alive; this does not prove a
source frame was in flight at every update. Simultaneous component publication,
immutable cross-function graphs, external quiescence without per-call guards,
source-effect ledgers, full scheduler handover and layout migration remain open.

Raw roots:

- `results/rt-live-matching-image-20261015-01/`: source/compiler records, all
  preparation and native build failures, final commands, retained derived IR,
  source snapshots and two round-trip-checked build archives.
- `results/rt-live-entry-matching-preflight-20261015-01/`: original WK-image
  refusal, before any source entry verifies.
- `results/rt-live-entry-substrate-boot-20261015-01/`: first combined native boot;
  boot success alone missed the later verifier structure mismatch.
- `results/rt-live-entry-substrate-preflight-20261015-01/`: faulted manager loads,
  no admission/execution credit.
- `results/rt-live-entry-substrate-preflight-20261015-02/`: final 132-object load
  cohort, 79 fresh entry admissions.
- `results/rt-live-entry-substrate-chunk-preflight-20261015-01/`: two fresh
  one-member guests using the automatic slicing runner.
- `results/rt-live-entry-substrate-paired-20261015-01/`: four native/compiled
  execution pairs, all 79 entry-admitted members.

Clang/LLVM is18.1.3. Source compiler records retain keys aff917c4cfbe6a4e3316ff41b42053483c68ca76c1261631cc59f40d756a1866
and d3ff86cebf9702eec96fd04d5036db2f44779a7a544889e110d5c1a96bc29d46;
the C runtime compiler key is b2bffcd53844efed27fe59b021d1e4e48a343a46d40293f8082fa5b34a1fd6b5.
Native commands record actual frozen source and compiler arguments. The Python
builder snapshot is the final orchestration source; recorded native commands,
source pin and object list describe the executed build. Owned build trees are
retired after analysis, CSV and implementation are pushed.
