# U, V, P and RT

U/V: [shape.cpp](shape.cpp) inlines an actual checked read of the first and
only word of a described saved-argument record. It requires the call's base
to be the final physical pointer formal, constant byte offset0, i64 result,
one nonvolatile/nonatomic i64 load in the defined checked reader, and no
unexpected memory-writing instruction. InlineFunction copies its guard,
terminal failure and load; ordinary InstCombine/SimplifyCFG follows. Do not
infer that the pointer loaded from the word is trusted: all subsequent object
reads keep their existing helpers and guards. No source bound/check disappears.

Ten originals match. Three new measured functions save1.6–2.8 ns beyond
cleanup, with zero compiler spills before or after. Guards move from callee
to caller and JIT size grows in two of the three. The eight-byte record remains
built outside timing, so this assigns no gain to construction. The remaining
seven changed bodies receive only full-object admission here. In particular,
this does not fix the previously reported empty-tree terminal failure in
first/root/last selectors; keep V's source-nullability repair separate.
[Paired controls](paired-summary.csv), [all135 computations](bytecode.csv).

P/RT: exact transformed native-entry-context ELF is compressed at
`results/proto-sched-cpu-query-cost-20261015-01/rt-context-01/packet.o.gz`.
It retains135 source GLOBAL bodies and842 writers, normally admitted at
15,455 processed instructions /3451 slots in P's image
`b9ba9ecd07741973925fb246e171e46b6e3fcb3e6a83a666d002679be8caa31c`.
This is the same image RT now uses for110 live entries. The source is RT's
`entry-component/component-final.bc` recovered from its pushed retained
archive, not private global maps. Use its matching entry authority table.
No activation or additional quiescence evidence comes from this prototype.

The three measured packet interfaces still differ from their native C entry:
`cpufreq_this_cpu_can_update` and `group_balance_cpu` take a saved-argument
pointer; `pick_task_rt` retains its unused rq_flags word plus that record.
Inlining its read does not restore the source registers. U must retain the
source object type/lifetime and physical argument mapping before these can
join RT's real-entry set. Five other functions here are already among RT's110;
only set_next_task_stop was observed in that separate live run, with no native
sample there. Its same-input body comparison here is3.13 ns native vs5.00 ns
compiled, excluding observation/setup costs.

Available compiler priorities, ordered by largest demonstrated absolute
excess rather than unmeasured BusyBox frequency:

1. Wide arithmetic: historical real-task cputime_adjust182–198 ns vs27–30
   native; exact common-width paths with the original wide fallback reach
   about30.3 ns in [the arithmetic prototype](../sched-cputime-body-cost/README.md).
   Its input protocol/current WK transport refusal stay separate from this
   object; RT's unpaired live80 ns spans do not price that arithmetic.
2. Loop proof bookkeeping: the rightmost tree walk reaches100 ns vs11 native.
   [Late cleanup/delayed first visit](../sched-selector-body-cost/README.md)
   measure0.6–5 ns cleanup saving and another10.3 ns on one node, but a new
   eight-byte spill loses2.2 ns on255 nodes. Preserve that regression.
3. Checked BPF reads and outlined scalar calls: these new query gaps reach
   about20 ns. One saved-word call accounts for the measured1.6–2.8 ns;
   remaining checks/helper calls are not separately priced. Next inspect
   pick_task_rt's pure scalar helpers and cpufreq's volatile byte-reader
   lowering without merging/reordering volatile accesses speculatively.
4. Register pressure: [carry reassociation](../sched-eligibility-body-cost/README.md)
   removes two spills for0.63–1.88 ns; exact arithmetic specialization saves
   more. All eight new bodies have no spills, though JIT prologues save registers.
5. Native calls and external loop state: earlier completion bodies with two
   native lock calls remain near native. Three of five native-call bodies
   and two of four loop bodies in this135 inventory are still untimed.
   Numeric iterator state is not an externally saved continuation.

Coverage is97/135,38 missing by name in [coverage.csv](coverage.csv).
[Contributor coverage](contributors.csv) separates measured and missing
bodies. This is not a complete set-wide dynamic ranking. RT's committed
[110-entry BusyBox result](../../../../../../experiments/rt-live/entry-callback-analysis.md) has one
group journal and whole-set rollback; normal batch text synchronization plus
a stop-machine rendezvous still does not prove all-task stack drain or NMI
publication atomicity. Retain old graphs while that obligation remains.
