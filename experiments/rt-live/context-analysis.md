# A scheduler set clears the stock loop-context refusal, 2026-10-15

**Functions active together: 103**, from one 106-original scheduler object.
Both complete copies load, the same journal switches native → first → second,
cancels, reactivates and rolls back under BusyBox. An injected workload failure
while version two is active restores every binding to native before closing
that journal. Five compiled functions execute in the first version and six in
the second; the sixth, `task_tick_stop`, can be invoked by the publication
rendezvous itself and receives no additional BusyBox-path coverage credit.

This is the newer WK 178-root cohort. Compared with the historical
[110-entry cohort](entry-callback-analysis.md), 18 previously absent bindings
now activate and 25 prior bindings are absent here. The current total is 103,
not a net count gain or the sum of two experiments. Fourteen prior source
roots, including 13 active entries, were already absent from the newer WK
selection. The [complete delta](../../archive/experiments/rt-live/context-data/cohort-delta.csv) and
[all 178 requests](../../archive/experiments/rt-live/context-data/requested.csv) preserve this scope change.

Raw evidence is `results/rt-scheduler-context-20261015-08/`. Extracts include
[counts](../../archive/experiments/rt-live/context-data/counts.csv), [actual bindings](../../archive/experiments/rt-live/context-data/bindings.csv),
[all preparation refusals](../../archive/experiments/rt-live/context-data/selection-refusals.csv),
[admission](../../archive/experiments/rt-live/context-data/admission.csv), [journal](../../archive/experiments/rt-live/context-data/journal.csv),
[entry bytes](../../archive/experiments/rt-live/context-data/entry-code.csv), [workloads](../../archive/experiments/rt-live/context-data/workloads.csv),
and [execution identities](../../archive/experiments/rt-live/context-data/identity.csv). Every normal native and
compiled controller exits zero; the injected-failure exit one/two reported
errors are intentional. No guest reports an Oops or panic.

## The actual refusal was introduced after verification

The [preceding 108-root object](frontier-analysis.md) independently verifies
but every cold binding refuses at the common L1 context check. Its original
ELF contains only standard helper IDs 153/154, already allowed by that check.
Read-only attribution of the **actual translated** bytecode resolves all 126
loaded functions: 23 ordinary calls target `bpf_per_cpu_ptr`, while two target
`arch_bpf_timed_may_goto`. The latter occur in `dl_clear_root_domain` and
`rto_next_cpu`. Linux's stock timed-loop fixup introduced them after admission.
[Call attribution](../../archive/experiments/rt-live/context-data/context-calls.csv) retains every resolved call.

The stock architecture helper uses the current function's initialized loop
stack slots and `bpf_check_timed_may_goto`; it does not require a BPF run
context. The existing bare-entry eligibility check nevertheless rejects that
call across the complete program graph. Its original loop count, timeout and
escape checks must remain intact.

A three-line cold-substrate candidate recognizes that stock internal call.
The C object builds, but its native image relink fails because two borrowed
thin-archive metadata members have been retired:
`common-catalog/probe.o` and `common-catalog/prototype-source/types.o`.
[Missing-input records](../../archive/experiments/rt-live/context-data/image-refusals.csv) retain both paths.
The candidate was never booted or credited as a fix. Its patch and failed
build commands remain raw; the live kernel edit was reverted. The executed
kernel remains `e96d53bd85913f540a76d132d39646061aa1befd` and the existing
image's original context checks remain in force. P's exact metadata inputs
are needed before that candidate can receive a native-image KVM check.

## One generated subset, unchanged bodies

The common `component.py --without-timed-loops` option reports roots reaching
the compiler's audited stock timed-loop branches, propagates the refusal
through compiled callees and relinks the remaining retained units. It uses
no function names or function-specific configuration. It removes no loop
check or source instruction and creates no inside-scheduler native fallback.
The complete 178-request selection retains 72 dependency, context, register
ABI or text-site refusals; a root can have more than one recorded dependency
cause. The resulting 106-original library has no unsupported timed-loop fixup.

Both copies independently check all 106 originals and ten support globals at
**4,907 instructions** under the unchanged 1,000,000 limit. All **55** surviving
source-write declarations bind through the matching ordinary libbpf; the
[bound-record extract](../../archive/experiments/rt-live/context-data/bound-authority.csv) captures each load's
actual cold options separately from the compiler input. Linux
globals and per-CPU storage remain the real objects. No verifier, budget,
JIT, interpreter, cache, native-set entry or KOperation changes in this run.

Cold preparation accepts 103 entries. `get_avenrun`, `min_vruntime_cb_rotate`
and `splice_balance_callbacks` retain their `EPROTOTYPE` refusals; register
compatibility alone does not establish every native caller contract. These
probes do not publish individual replacements. The accepted 103 entries bind
in one batch per transition through one descriptor and journal. Stale source
version `ESTALE` leaves the first version active; the failure arm cancels the
whole second version and closes cleanly.

With observers detached, all **206 native jumps** target their actual JIT
global addresses and all **206 JIT prefixes** contain their original
ENDBR/NOP patch areas. Normal source calls add one direct entry jump, without
an activation lock, atomic, lookup, ticket or counter. Source bodies and
ordinary JIT prologues still determine their total cost.

The [published protocol limits](entry-analysis.md) remain: stock batch text
synchronization is followed by a stop-machine rendezvous. This does not hold
all CPUs stopped throughout every text store, establish simultaneous NMI
publication, or drain every suspended old frame. Published old graphs remain
resident; physical retirement is open. Rollback restores bindings, not earlier
scheduling effects or task/runqueue state. Layouts remain unchanged.

## Real-path timings and bounded differential

All three guests use four KVM CPUs, 2 GiB, and actual `tsc` clocksource
readbacks before and after the workload. The native and compiled arms complete
54/53 BusyBox blocks with identical block contents. Both use the same removable
`bpf_ktime_get_ns` observers; the samples are TSC-backed spans, not raw cycle
counts or the isolated price of entry binding.

| Function | Native median / p99 ns | First median / p99 ns | Second median / p99 ns |
|---|---:|---:|---:|
| `account_system_time` | 90 / 450 | 220 / 800 | 350 / 900 |
| `arch_cpu_idle_exit` | 70 / 340 | 150 / 870 | 150 / 840 |
| `calc_global_load` | 270 / 620 | 250 / 380 | 250 / 460 |
| `post_init_entity_util_avg` | 70 / 250 | 130 / 490 | 120 / 740 |
| `vruntime_eligible` | 60 / 640 | 120 / 800 | 90 / 710 |
| `task_tick_stop` | unavailable | unavailable | 315 / 380 |

The last row has four compiled samples and no native comparison. The complete
[per-function CSV](../../archive/experiments/rt-live/context-data/per-call.csv) includes blank cells for every
unobserved entry. Matched-input effects, code placement and observation effects
remain unresolved; these measurements do not establish direct-call-equivalent
performance. Paired medians differ by -20 to +260 ns in these observed rows.

The fixed first-2,048-per-CPU/function/version windows retain 17,742 native
and 28,308 compiled spans, omitting 154,955/110,347 later spans. These p99s
are bounded-window quantiles, not complete workload tails. The
[sampling extract](../../archive/experiments/rt-live/context-data/sampling.csv) retains both arms' context,
pairing and omission counters.

One shared empty-input, no-memory-effect case (`arch_cpu_idle_exit`) matches
in both versions: one checked function, two versioned comparisons, zero failed
functions. **102 active functions lack a function-level differential.** The
[differential](../../archive/experiments/rt-live/context-data/differential.csv) and
[captured cases](../../archive/experiments/rt-live/context-data/differential-cases.csv) do not promote BusyBox
completion or unpaired stateful observations to a general semantic proof.

The urgent disk cleanup was completed and pushed before this resumed run:
197 cited/pushed RT outputs and 40 inactive build outputs were removed,
18,797,961,216 allocated bytes in total. The active inputs and uncited results
were retained; the [removal manifest](../../archive/experiments/rt-live/frontier-data/cleanup.csv) remains committed.
This step creates no compressed build experiments. Its inactive outputs are
removed after this analysis and CSVs are pushed.

Cleanup (2026-10-15): removed 2 cited, pushed raw run directories and 36 inactive build outputs/intermediates (722771968 allocated bytes); retained one active RT input tree and the native-replay receipts; [exact paths](../../archive/experiments/rt-live/context-data/cleanup.csv).
