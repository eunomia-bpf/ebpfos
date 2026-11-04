# Per-CPU operand check: result and compiler handoff

The complete hedge admits217/827 originals, versus118 without inserted
NULL/backedge checks:99 gains,0 losses. WK's209-body checked checkpoint already
has NULL/loop checks; our array/real-global bound rules add8 to it. This final
NULL rule adds0 and loses0. Counts are own-body verifier verdicts, not active
kernel entries or complete component coverage. [All827](functions.csv).

The final split is217 admitted/182 independently rejected/163 not reached/
265 not compiled. Logic/init accounts for130 admissions out of604 originals;
tracing forwarders41/42, instrumentation44/173 and init wrappers2/8.
The original compilation refusals remain234 missing native-frame inputs,
24 unavailable real-global bindings, five outside-module source calls and
two unsupported pointer exchanges. A numeric check does not recover an
unavailable physical argument, object binding or callee body.

For U/P: source `__do_trace_sched_waking` (id4291) reads a volatile per-CPU
pointer from real `tracepoint_srcu`. The existing NULL pass misses the address
operand of the lowered inline per-CPU instruction. Match the existing
`ebpfos.koperation.percpu-rmw` descriptor and validated footprint, address
argument0 loaded from memory; branch on NULL immediately before the first
operation. Success uses the same typed pointer and original operations. Its
success block dominates the decrement's use, so one check suffices for both.
Do not check the amount argument or assert a new pointer type. Keep every
source writer declaration and BTF/per-CPU tag. No copy, saved state or resume.
The implementation removes only an optimization-only LLVM nonnull load promise
if present, so that it cannot erase the explicit test; actual BTF tags remain.

All29 matched units receive one check each. All562 units are inspected;120
linked roots contain a changed unit. Five retain their unavailable real
provider. The115 changed complete programs are freshly checked in two real
four-CPU/4-GiB KVM guests, with the unchanged image/loader/field-authority table.
Old named witnesses from every affected program are discarded, including
unchanged bodies inside that program. Only442 whole unchanged root witnesses
are reused. All new objects have at most36 functions. Three structural host
controls inspect the real source unit, missing-descriptor and constant-NULL
nonmatches. [Sites](sites.csv), [fresh attempts](new-loads.csv).

Every changed tracing unit now reaches a later native-boundary rejection:
`arg#0 pointer type UNKNOWN must point to scalar, or struct with scalar`.
For4291 the log shows a load of `tracepoint.funcs`, a NULL check, a load of
`tracepoint_func.data`, then `__SCT__tp_func_sched_waking`. That data argument
has `rdonly_untrusted_mem(sz=0)` and a void BTF pointee. Another NULL or integer
comparison cannot establish its type, lifetime or extent. SC/U need the real
closed callback targets or a valid typed interface for that data. No native
fallback, unchecked cast or invented BTF assertion was added. Across the full
set this opaque-boundary first failure occurs72 times;9 bodies still reject
write authority and8 require a referenced/trusted pointer. All remaining
messages stay in [failure-classes.csv](failure-classes.csv).

The hedge therefore does not implement a universal runtime type check for
arbitrary Linux pointers. The current boundary contracts still check real
types as usual. A runtime comparison may select among already typed objects or
closed function targets; it cannot turn an arbitrary address into such an
object. Missing boundary contracts and native-frame lowering remain explicit
stops, even with NULL/bounds/budget insertion enabled.

The earlier same-image diagnostics measure a NULL branch at+0.3125ns/call,
a real-global word check at+0.625ns and valid array selection at0.625–1.875ns.
Those paired128-call windows, loaded BPF/JIT extents and error controls are in
the two linked prototype reports. The prior iteration-budget diagnostic is
separately scoped to another image,13.4–24.5ns for16–128 iterations. No new
per-CPU tracing timing, original scheduler/native comparison, BusyBox failure
non-exhaustion or original scheduler execution is claimed. Error handling,
source cleanup and error propagation need their own source semantics; this
image's terminal UD2 failure is not a recoverable Linux return.

Identity remains WK032528Z/1b25d387c, LLVM18.1.3/BPFv4, boot image SHA256
4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a.
There is no verifier, JIT or budget change. This retained image historically
has a2048 subprogram cap rather than upstream256; new objects use at most36
and the initial census at most48. No tested object needs the extra cap; this
is not pristine-upstream kernel coverage.

Raw `results/proto-sched-percpu-operand-checks-20261016-01/` retains the pass,
562 unit receipts,115 fresh load outputs, two KVM groups, complete source/BTF
logs, host controls and merged named evidence. It borrows only its earlier
two prototype runs and WK/image inputs in place. No canonical IR, BTF or image
copy, product change, whole-image batch, own .build tree or RT activation
credit. U/V/P/WK receive this exact shape and the retained boundary failure.

Raw retirement (October16): this completed run's raw tree has been removed
after its analysis and CSV were pushed. Source and extracts remain; see the
[retirement record](retirement.md). Earlier raw-retention statements describe
the state at result publication. Rerunning the incremental commands requires
regenerating their earlier-run inputs first.
