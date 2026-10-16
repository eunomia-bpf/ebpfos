# Per-call spans with matched memory branch inputs

Two independent native/compiled KVM pairs classify real
is_mergeable_anon_vma calls by their entry anon_vma relation, merge direction
and return value. The unchanged compiled and native bodies both see populated,
shared pointers and return true. Within that branch, the results repeat:

| Merge direction | Native median | Unchanged compiled median | Median difference | Native p99 | Compiled p99 |
|---|---:|---:|---:|---:|---:|
| Previous VMA | 30 ns | 40 ns | +10 ns | 40 ns | 60 ns |
| Next VMA | 30 ns | 30 ns | 0 ns | 40 ns | 50 / 40 ns |

Each cell's distribution retains 2,048 reservoir samples per guest; the two
pairs use separate native and compiled guests and reverse arm order. These
match a source branch's logical inputs and result, not identical object bytes
or allocation histories. No changed-policy row is presented as equivalent
native overhead: it deliberately returns false on shared populated state.

Raw: `results/ev-eval-20261016-10/`.
[Comparisons](state-comparisons.csv), [every state distribution](state-spans.csv),
[exclusions](state-exclusions.csv), [whole workload rows](state-workloads.csv).
Of 12,928,000 selected entries, 12,927,301 spans pair; 699 are excluded for a
task context-switch epoch change. Input/identity losses, migrations and
unpaired exits are zero. All observers report zero recursion misses. State
reservoirs retain 32,768 samples in total; their replacement counters describe
sampling, not missing calls.

The removable fentry/fexit observer selects only the named memory worker,
including fork children, during fixed-work phases. It reads the input relation
before the entry timestamp, and takes the exit timestamp before return-side
bookkeeping. Those reads warm the fields that the source will read. The span
also contains tracing entry/exit machinery; observer overhead is not
subtracted. The 10 ns granularity and independent guests preclude interpreting
zero difference as zero production overhead or claiming few-nanosecond
precision. Epoch exclusions do not bound interrupted-call latency. Ordinary
execution has no source observer and is reported separately.

The revised body has shared-state medians 40–50 ns, despite reducing the
ordinary protection workload time by 58.8–61.7%. The policy avoids downstream
merging; it does not make this predicate faster. See
[ordinary benefit and retained-state costs](../usefulness/state-analysis.md).
Older unstratified 90/100/110 ns medians are a different observer and workload
window, not a time series for this result. Other functions, colder states,
full-subsystem execution and a native changed-policy oracle remain open.

All runs use four vCPUs/2 GiB, actual TSC readbacks, Linux7.1.8 #6 built with
Clang/LLD18.1.3, and the same borrowed image as the prior EV experiment. The
inherited 2,048-subprogram cap remains; the million-instruction limit is
unchanged. This is partial native Linux, with one compiled memory entry in
compiled arms, not whole-kernel or pristine upstream-budget evidence.
