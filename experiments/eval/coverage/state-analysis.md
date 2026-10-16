# Counted memory calls behind the per-state comparison

The new experiment isolates one already linked ordinary memory function,
is_mergeable_anon_vma. Four observed KVM guests record 12,928,000 selected
entries from normal mprotect and fork/COW work. Each native guest records
3,232,000 calls; each compiled version records 1,616,000 calls per guest.
Raw: `results/ev-eval-20261016-10/states/`.
[Calls and paired spans](state-calls.csv), [observer misses](state-observer-misses.csv),
[input classes and results](../overhead/state-spans.csv).

Calls use the kernel's original entry and real callers. The observer attaches
to the native entry in separate native guests and to each independently
loaded compiled body in compiled guests. It filters the memory worker's name
and fixed-work phase, including untimed setup/fork checks within that phase.
It is not a whole-guest call count or another installed-function cohort.
All attached observers report zero recursion misses; 699 epoch-changing
spans are excluded from latency distributions, not entry counts.

Native and unchanged compiled calls take the shared-populated true-return
case. Revised calls include shared-populated false returns and 8,000
unequal-populated false returns per guest. Different input/result distributions
are retained rather than pooled into a native cost comparison.

Whole-cohort execution coverage remains the previous 254 installed /79
observed result, including49 scheduler originals and52 BusyBox members.
RT's later267-entry binding result is not recounted here. This experiment
adds per-state evidence for memory code, not subsystem completeness or
new driver execution. The same partial-native image and inherited
2,048-subprogram cap remain; no whole-image batch runs.
