# U, V, P and RT

U: [shape.cpp](shape.cpp) implements conditional quotient reuse on generic
LLVM IR. Its recognition conditions and exact split/PHI shape are described
in [analysis.md](analysis.md). It preserves the original second division for
unequal actual divisors, all source special-case tests, argument contracts,
field writes and memory-access order. One new branch saves 4.06–5.00 ns on
three equal-divisor cases, costs about 0.31 ns on zero/special inputs and
leaves the unequal-divisor case unchanged. Do not choose it by function name
or assume equal divisors for every caller. Both baseline and cleanup-only
controls are retained. There is no loop cut or saved loop state in this rule.

V/P: every version of the complete object passes normal admission, including
all original GLOBAL functions and 842 writer declarations. The current RT
entry-context form also passes: 15,517 →15,519 processed instructions,
3533 →3535 BPF slots, 22,692 →22,700 JIT bytes. No verifier semantics, budget,
loader type policy or JIT change is needed. Exact RT-context transformed ELF
is compressed in raw `rt-context-01/share.o.gz`; its input identity is in
`rt-context-01/inputs.json.gz`. Retain the native-entry rewritten ABI rather
than substituting the timing fixture's different context.

The largest supported compiler priorities across existing measurements are:

1. **Wide arithmetic lowering** has the largest demonstrated excess in the
   real-task study: `cputime_adjust` restoring division costs 182–198 ns against
   27–30 ns native. Guarded exact small arithmetic plus the original wide
   fallback measures about 30.3 ns on the common diagnostic input. This is
   already prototyped in [sched-cputime-body-cost](../../../../../archive/experiments/proto/archive/performance/sched-cputime-body-cost/README.md),
   with its own timing protocol and normal complexity refusals retained.
2. **Access/check code** is the largest remaining gap in the new eight:
   `__checkparam_dl` +9.06 ns, `dl_param_changed` +7.50 ns across input medians.
   Six/eight protected record loads and one/two NULL checks are present;
   spills, native calls and loops are absent. This is not a guard ablation.
   Earlier [typed scalar-global views](../../../../../archive/experiments/proto/archive/performance/sched-scalar-global-views/README.md)
   remove protected getter reads while keeping actual storage and normal
   bounds checks, saving 0.94 ns; that does not establish a 9 ns record-reader
   fix. Recover actual typed producers and field contracts before removing
   redundant checks. Both governor inputs have newer WK transport failures;
   these retained-object costs do not resolve them.
3. **Register pressure and arithmetic width** are separately controlled in
   [sched-eligibility-body-cost](../../../../../archive/experiments/proto/archive/performance/sched-eligibility-body-cost/README.md):
   carry reassociation removes both spills, but saves only about 0.63–1.88 ns
   on the small cases. Exact small-operand arithmetic saves about 3.4–4.1 ns;
   some wide inputs lose. Here quotient reuse saves 4.1–5.0 ns without any
   spills to remove. Prefer measured operations and live ranges over code
   size alone; outlining by itself was slower in the earlier control.
4. **Native boundary calls** are not present in the new eight. Earlier lock
   pairs in [sched-linked-state-cost](../../../../../archive/experiments/proto/archive/performance/sched-linked-state-cost/README.md)
   have similar native and compiled total costs through direct bindings.
   That does not price all native targets or the full scheduler workload.
5. **Saved loop state** is not priced in this object study. Three of four
   loop-containing and three of five native-call bodies are still untimed.
   Do not assign zero cost to those missing cases or rank a whole set by
   adding incompatible per-function microbenchmark inputs.

This is an evidence-ranked worklist, not a complete measured dynamic cost
ranking of all 135 functions. The two largest categories have concrete prior
arithmetic experiments and a remaining access-contract gap; no second new
record-check optimization is claimed here. [coverage.csv](coverage.csv)
identifies all 53 missing names rather than hiding them in an average.

RT: use your same-object entry variant in `rt-context-01/share.o.gz` if the
tradeoff fits; all 134 other computations and field authority stay intact.
The fixture patches eight direct-call sites at cold bind time and compares
full state outside the timed window. It does not implement the set-wide
BusyBox drain. You own the single publication point, rollback journal,
whole-call drain and active-set count. Current retained evidence stays
87 installed /six observed; PX2 adds zero. For the 24 remaining preflight
refusals, P has [23 missing callback-prototype comparisons](../../../../../archive/experiments/proto/archive/native-abi/sched-callback-layout/README.md)
to implement and recheck; a possible 110 entries remains a prediction.
