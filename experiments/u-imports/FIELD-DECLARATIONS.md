# M3 field declaration inputs (2026-10-04)

`field_declaration.py` joins M3's field-level `field-ownership.tsv`, its
versioned manifest and the matching image's raw BTF. It emits **3,325**
syscall-program scalar field candidates
with the component, exact BTF type ID and layout version, field name, byte
offset, byte size and writer source. It omits ambiguous field owners,
pointer or aggregate fields, bitfields, duplicate names, mismatched offsets,
and fields without one writer source. The exact-image table and generation
output are in `results/u-owned-fields-20261004/`. Its exclusion test passed.

The earlier whole-struct filter produced 2,490 rows. M3's field-level table
adds 884 rows and removes 49 that its
exact field evidence does not support. The `hrtimer_cpu_base.expires_next`
candidate remains at BTF ID 36527, offset 24, size 8. The generated rows
are declaration **inputs**, not a grant: M3 labels single-source matches as
candidates and cannot prove exclusive ownership, aliasing or lifetime.

`program_fields.py` now projects those rows onto compiled cut functions by
an exact writer-function and source match. It excludes a function if its
candidate fields name more than one component. On the committed M3 snapshot
and frozen cut cohort, it emits **315 field rows for 140 compiled programs**;
**14** multi-component programs are excluded, and **26** of the 140 programs
already pass the stock verifier for unrelated reasons. The `hrtimer_reprogram`
row maps to program 6355 and the same `expires_next` BTF layout. Raw inputs
and output: `results/u-owned-fields-20261004/`.

The selected 1,031-function cut still has **891 compiled / 224 admitted**
synthetic entries on the matching image. Its latest first-failure table has
26 read-only cases: 16 say `only read is supported` at a BTF pointer and ten
stop at another read-only memory form. Of the 16 BTF writes, only
`hrtimer_reprogram` clearly matches a scalar field of an M3 single-source
candidate: `hrtimer_cpu_base.expires_next`, BTF ID 36527, offset 24, size 8.
Several other first writes target `task_struct`, which M3 marks
shared/unresolved. Therefore no admission change is claimed from the
declaration input alone.

Previously the stock `btf_struct_access` callback received a verifier log,
BTF pointer state, offset and size, without a program or component. The
current component descriptor is sealed **after** BPF program load, too late
for verification. A union of all candidate fields would grant every syscall
component the other components' fields. The generated rows are therefore
not installed as write authority. Exact per-component binding at load time
must be resolved before enabling this declaration; M3's ownership is itself
candidate evidence, not a proof of exclusivity or lifetime. The standard
verifier's type, offset and size checks remain unchanged.

Kernel commit `953b1ab38` passes the loading `bpf_prog` to the standard
`btf_struct_access` program-type callback. It preserves the existing
sched-ext callback and all current write decisions. The canonical config's
`kernel/bpf/verifier.o` compiled; raw output is in
`results/u-field-hook-20261005/verifier-build.log`. That config disables
sched-ext, so its callback was updated by signature inspection but was not
compiled in this variant. No field-write grant or syscall callback is
installed yet, and no admission gain is claimed for this plumbing step.

The unchanged cut objects and registration image were rerun in nine
four-vCPU KVM batches: **891 compiled / 224 admitted**, **165** native
permission first failures, **0** exclusive-map failures, and **0**
unregistered KOperation failures. Case 14092's console log spliced an RCU
stall into both its `PROGRAM PASS` and case-return lines, initially making
the parser count 223. Its intact `LOAD_RESULT 0` and a focused one-case
guest retry both show admission; the parser now uses that load result when
the human-readable lines are torn. The corrected rerun has exactly the same
admitted IDs as the prior complete run. Raw evidence and hashes:
`results/u-program-fields-20261005/`; prior run:
`results/u-global-data-probe-20261004/full891/`.

This step changes declaration inputs and admission parsing only. Its
accepted-function delta is **0 compiled / 0 admitted**; no program received
field-write permission. The latest separate composed route is 26 substituted
and 23 exercised; composition was not rerun.
