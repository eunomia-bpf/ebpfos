# Source dependencies remain separate from checked native boundaries

**5,160 of the 11,187 compiled originals reach an uncompiled original in the canonical source call graph.** This includes1,016 own-admitted and999 already-linked roots. The open-boundary census still haszero actual dependency-not-compiled stops:its other original bodies use checked native boundaries. Both observations can hold simultaneously. Neither supplies all-eBPF closure-complete admission;that remains **unmeasured**. This is a source worklist,with0 compiler orKVM calls and0 headline change.

The input is the canonical20,965-original inventory with45,353 distinct internal call edges,joined by **function name** to the completed e98bb census andthe3,381-name checked link union. Internal source edges are followed transitively andcycles deduplicated. The failed callee itself is excluded from its caller count. There are9,778 uncompiled originals in this frozen compiler recipe. [All ranked callees](uncompiled-callees-01.csv),[remaining rows](uncompiled-callees-02.csv),[all original projections](source-functions-01.csv),[scope counts](counts.csv),[exact input hashes](inputs.csv).

| Uncompiled source callee | Compiled roots reaching it | Own-admitted roots | Compiled BusyBox roots |
|---|---:|---:|---:|
| queued_spin_lock_slowpath |4741|899|562|
| __do_trace_cap_capable |4139|715|465|
| put_dec |4093|712|456|
| get_symbol_offset |4086|710|456|
| get_symbol_pos |4086|710|456|
| kallsyms_expand_symbol |4086|710|456|

Counts overlap heavily;repairing one callee does not admit this many callers. In particular,the broad logging/formatting dependency component does not justify moving system logic wholesale into the native set. The maintainer's smallest hardware-facing out-of-line boundary criterion still applies. No native declaration orregistration isadded here,andno native boundary is treated as an eBPF body.

This diagnostic deliberately applies **no native exemptions**. It answers which original source bodies remain compilation obligations in a native-free plan. It does not replace the declared-set cuts oropen-boundary stage. The graph precedes inlining,lowering andcurrent compiler-generated helpers;some source calls disappear orchange representation. Its indirect sites have no target expansion here,andexternal/native imports are not internal edges. Source assembly anddirect external-call counts remain per-root columns. Consequently a source dependency is **not** an observed loaded-object blocker,andabsence of an uncompiled internal callee is **not** proof of closure. A real closure verdict still requires the actual compiled callees as global subprograms,checked imports andper-subprogram attribution in KVM.

BusyBox has592/765 compiled roots reaching an uncompiled internal source body,including102 own-admitted and91 linked roots;524 compiled roots reach a source indirect-call site. Scheduler has257/646 such compiled roots;its646 count is this frozen own-body recipe,not the814 strict-cut recipe. These secondary rows leave the one whole-image headline unchanged. Own admission andruntime linking are never overwritten by this projection.

Raw receipt andthe exact reader are compressed under the existing active corpus `results/wk-open-image-20261018T032107Z/source-dependency-frontier*`;no new results root orcanonical IR/BTF/image copy. The sole P9 supervisor continues withthe next whole-image epoch no earlier than15:21UTC. Source dependency rankings support planning;the actual first-stop classes andcompiler/verifier identities remain in the completed-census analysis.

[Independent traversal](readback.csv) checks every9,778 ranked callee,all20,965 root projections andall3 scope totals against direct adjacency-set walks,without the production Reachability helper. All counts match. The first readback correctly refuses a live ledger changed by RT arrivals;the exact3,381-row ledger is then recovered byte-for-byte from pushed571b27b39 andretained compressed. No projection orverdict is regenerated. The current collector separately incorporates read_null,write_full andwrite_null from RT’s[file-entry run](../../../../experiments/rt-live/file-entry-20261018-02-analysis.md),bringing the live union to3,384/≥243 witnessed;these new arrivals do not rewrite this frozen dependency endpoint.
