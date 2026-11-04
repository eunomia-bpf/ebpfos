# U / V / P handoff: preserve the caller's object proof

The frozen113914Z WK table has190 admitted scheduler originals. This run
adds five direct body comparisons;62 earlier scalar measurements remain
historical, with identical normalized body bytecode in the 113914Z table.
All20 task-form/control ELF files reproduce exactly from its 113914Z inputs.
123 originals still need timing. Do not present67 as190, or as67 new timings
on this image. No real Linux entry is replaced here. WK123955Z subsequently reached198;
post-freeze.csv records nine gains and one loss. All five timed and62 historical
originals survive, but this census remains frozen at190.

For V, implement specialization/argument propagation from a proven producer:

```text
current = bpf_get_current_task_btf()       # actual trusted non-NULL object
call specialized_task_reader(current)    # checked arg:trusted interface

specialized_task_reader(task):
    original source body, including its NULL branch
```

Every caller of that specialized global must satisfy the stronger interface.
Keep the general untrusted form for callers lacking that proof. Do not infer
trust from the type name, a NULL test, a byte container or a loaded pointer.
The proof concerns the live current-task allocation, not all of its pointer
fields. In the end-state compiler, all entry producers/call edges retain their
normal checks; the native carrier is only this concrete measurement fixture.

Changing only the formal metadata leaves compiler-emitted body bytecode
identical. The existing verifier then prunes the NULL path and permits a normal
typed load; its ordinary JIT omits46 bytes of protected-read/NULL machinery.
All five wrong NULL callers reject, and all45 positive globals verify normally
at7–13 processed instructions. No check, budget or JIT implementation changes.
The explicitly optimized NULL-deletion form produces the same JIT body, so
avoid attributing a second runtime saving to it. It can remove the terminal
instruction before the conservative generic-entry restriction is considered;
no test-run execution claim for that third form is made here.

At nice0, compiled baseline→checked-input ns/call is task_prio3.350→2.461,
task_can_attach3.359→2.490, sched_task_on_rq3.965→2.451, idle/stop CPU
selection3.057→2.490. Separate-native medians are2.139/2.441/2.441/2.148/2.139.
These are1024-call window means, not individual-call p99s. All source fields,
return values, tails and per-copy controls are in the CSVs. Identical JIT bodies
still have phase/address spread; some native controls reach3.34ns. Keep those
negative contrasts, and do not assign sub-nanosecond deltas to individual
instructions. All75,840 windows compare exact inputs/results.

For U, the earlier PELT table result remains historical:
[exact switch-to-table shape](../../../../../../experiments/proto/archive/performance/sched-body-cost/handoff.md) preserves the
source default/bound and saves0.61–1.82ns in its paired cohort. But the 113914Z
table loses PELT at `kernel-globals: live Linux allocation lacks real kernel
storage`, before its body check. Restore the real allocation binding first;
do not price that lost admission as a 113914Z admitted performance candidate.
The two cohort changes are in cohort-drift.csv. The repeated NULL optimization
here is a negative runtime control, not a second independent saving.

For P, the complete LLVM frame census identifies actual spills in ten originals, twenty slots/148B total. Largest are
cputime_adjust(7 slots/56B), select_idle_core(4/24B), vruntime_eligible(2/16B).
Six others have8B each and sched_use_asym_prio4B; all names are in the CSV.
Native prologue saves are separate. All ten remain untimed; the seven-slot
body also calls native spin-lock functions. Benchmark it with a real protected
prev_cputime and valid scalar inputs/outputs before choosing a spill rewrite.
The earlier calc_load_n weighted-sum factor removed a register save but did
not produce a reliable general speed win.

52 native boundary sites in46 originals, especially the38 newly admitted
trace wrappers, remain unpriced. Obtain actual callback/link objects and their
lifetimes from real registration/entry paths; no fabricated raw trace link or
NULL path can measure the native call. Ten untimed loop bodies still need
valid object/state setups. A complete cost ranking across the190 remains open.

RT receives the same direct shape: actual physical ABI, resolve/pin parent and
native symbol once, patch a static call outside source calls, retain the graph
until callers drain. The current-task fixture passes a real task and holds
preemption/IRQs only around the short measurement window. There is no per-call
lock, atomic, binding lookup, reference accounting or observer in the bodies.
This proves no general scheduler/IRQ/NMI quiescent boundary or set-wide switch.
