# RT / U / V / P handoff

RT: default direct activation now has zero observers. `entry_run.py --observe`
sets `RT_OBSERVE_CALLS=1` for explicit instrumentation. The normal native CALL
and patched E9 reach the checked JIT directly; all 135 entry pairs in both
copies were decoded and matched. Reuse your existing one-quiescent-point
group, one journal and rollback unchanged. Component log level 4 requests
statistics instead of filling the log and returning ENOSPC. The changed
linked object keeps 137 original bodies / 372 writer rows and binds the
same 135 entries, all together under BusyBox. It does not increase coverage
or supply new per-call timing. Rebuild from the recorded component IR and
real image binding using `reproduce.md`; input/output hashes are retained.

U: normal general scalar outlining now shares pure index/next calls, then
proves and restores narrow bit searches to the existing checked TZCNT
instruction. No Linux function names select the optimization. The five
actual shared pairs are in three CPU sum bodies and dl_clear_root_domain;
thirteen helpers rewrite, eight call sites inline. Every input value is
covered by the compiler's high-bit-unconstrained proof. Adding tzcnt64 to
the existing fixed ABI catalog fixes the observed missing authoritative
binding. Keep the real image's binding rather than inventing an ID. The
ordinary cttz pass also uses that descriptor for variable i64 counts; the
32-bit, leading-zero and absent-descriptor cases retain their old paths.

V/U: remaining per-CPU helper and NULL/range checks need actual CPU-domain
and object-lifetime proof. Preserve the typed result of bpf_per_cpu_ptr
through interior-pointer formation and direct native-call checking. Do not
replace it with integer address arithmetic or mark it trusted merely
because it is a global. RT's inlining of the two nine-instruction native
lock forwarding bodies rejects at the real trusted-pointer boundary.
Keep arg/context contracts when making that call direct. Typed scalar
views for calc_load_update/__num_online_cpus can remove guarded reads only
when the normal verifier can establish their origin. The native version
uses the same global loads; extra address materialization is not a symbol
lookup on each call.

P/U: retain P's zero-high divide fallback and RT's word-product/constant
quotient improvements. This experiment did not rebuild pre-lowered wide
arithmetic, so do not add its savings to those separate results. The full
nonzero-high division remains the largest instruction expansion. Any new
single-instruction lowering needs its ordinary generic proof; no native
algorithm bypass. Per-CPU INC/DEC operand setup and unused instruction
outputs are the next visible code-generation expansion: four sites in
double_rq_lock, two in balance_push_set. Remove only output/operand work
proved dead while preserving the source preemption effects and the actual
instruction contract. Memory ALU load/AND/store and signed-load/two-shift
sequences are stock BPF/JIT shapes; keep kernel/JIT policy unchanged.

[Instruction comparison](comparison.csv), [classified original](base-classified.csv),
[classified changed](scan-classified.csv), [native caller windows](caller-windows.csv),
[native boundaries](native-boundaries.csv), [entry bytes](entry-code.csv).
No conversion of static instruction counts into nanoseconds is claimed.
