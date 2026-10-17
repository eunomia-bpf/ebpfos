# Check source control flow before field construction facts

**Replaceable-in-place gain 0; scheduler linked in place 271/827, new 0.**
This batch repairs constructor evidence before field hints may justify reads.
The independent WK board at capture has 2,366/20,965 linked names, with its
published residency limits. No original admission, execution, per-call cost,
per-process or agent-evolution gain is attributed to this metadata change.

A source CFG's last store is insufficient when inline assembly can return,
jump out, change the stack or otherwise escape that CFG before the store.
The previous sequential field analysis could invalidate the value at such an
instruction, then recover a later store that never actually executes.
Available-externally bodies also supplied some facts despite not being retained
linker definitions. These were unsupported summaries; no read had been promoted.

The common C++ rule checks the retained definition and the assembly control
obligation before enumerating normal-return field values or mapping them into
actual caller storage. Interposable, unretained and naked definitions refuse.
Assembly must pass the existing complete binding/MC encoding/decoding proof,
including its stack/control restrictions. Memory effects still have their
separate field check. An ordinary later store cannot repair unknown control.
Numeric producer inference uses the same requirement; an empty barrier or
proved value-preserving instruction no longer opens its return graph merely
because it is assembly. Unretained return producers remain unusable downstream.
No source instruction, assembly template, LLVM optimization attribute, field
permission, kernel check or verifier budget changes.

The first local probe tried accepting decoded stores for control separately
from their value effects. A store to a return slot, including through a derived
stack register, defeats that argument without assigning RSP. The final rule
therefore conservatively requires the existing value-preservation proof too.
The superseded changed headers/tool/metadata are compressed under
`results/u-field-return-control-20261017/superseded-control-probe.tar.gz`;
those results are not credited or used below. No invalid stack-writing control
executes. Unresolved relocations and layout directives remain refusals.

## Retained Linux source

Both tools use the same 21,046 preserved Linux bodies and matching runtime358
BTF/ELF. This is a read-only source-metadata traversal, not a whole-image
compilation, admission or linking batch. All 13 before outputs match the
preceding published constructor-effect outputs exactly.

- Of 4,265 field summaries, 1,997 lose an unproved normal-return count;
  **52 also withdraw a field value across 31 functions**, including three
  previous nonzero-address candidates. The other 1,945 were already unresolved.
- Of 11,873 mapped construction results, 2,937 lose an unproved storage/return
  summary; only **three lose a value**, across two of those same functions.
  Their remaining value, storage and phase obligations are retained.
- Numeric bounds recover **173 results and two arguments**: 2,854→3,027
  result bounds and 627→629 argument bounds. These are producer evidence,
  not new field invariants. The two formal maxima are large unsigned
  representations of negative source results, not small loop bounds.
- Every one of the **173,418 writer/initializer observations** and all exact
  write-authority tables remain identical. Ten outputs are byte-identical;
  only the two constructor tables and numeric-call evidence change.

Scheduler changes cover 52 named bodies: 103 direct summary records, 347 mapped
records and seven new numeric result bounds. Eight actual field values withdraw
from `init_rt_rq`, `init_wait_entry` and `init_wait_var_entry`; an unresolved
source machine effect must be proved before their list facts can be restored.
The seven numeric results include `can_migrate_task`, `sched_update_scaling`,
`cpudl_init` and `cpupri_init`. No corresponding admission or link was rerun.
The real `pcpu_create_chunk` retains all seven sequential values and six source
nonzero guards, unchanged; exclusive ownership, initialization, lifetime,
publication and replacement remain open.

[Changed direct fields](postconditions-changes.csv),
[mapped results](construction-changes.csv), [numeric bounds](numeric-bounds.csv),
[scheduler records](scheduler.csv), [per-CPU constructor](pcpu-family.csv),
[table identities](tables.csv), [preceding identities](preceding-metadata.csv),
[inputs](inputs.csv), [counts](counts.csv).

Hints remain **inference 0 / existing Linux annotations 213 / proposals 1**
(135 RCU, 78 per-CPU). Read promotions 0; new production annotations 0,
existing total 1; inserted runtime checks 0. All 3,812 scalar-field graphs
remain open, with 85,263 unresolved writer effects and 22,594 unresolved scalar
spans. A retained return value supplies no concurrent stability, trusted
pointee, initialized phase or authority to read through it. This batch does
not establish PoC #1's end-to-end field hint or PoC #3's complete retry semantics.

## Controls and native KVM counterexample

Nineteen paired cases exercise the same inputs before and after: hidden/direct
and indirect transfers, return instructions, stack changes and stores, raw
bytes, alternate sections, unknown bundles, unretained/interposable bodies,
empty barriers and proved register instructions. Source IR remains unchanged.
The existing source-call, mapped, returned-object, saved-cell, confinement,
assembly, integer and constructor suites pass 36/67/26/25/34/50/9/31/15 cases;
25 field-tool controls also pass. [Controls](controls.csv),
[paired observations](paired-controls.csv).

One fresh four-CPU/1 GiB KVM guest runs a diagnostic native function on unchanged
canonical Linux. The function stores NULL, executes `xor eax,eax; ret`, and has
a later volatile store and LLVM return that are never reached. Its actual
machine disassembly retains both stores with the early return between them;
there is no stack frame to skip. All **1,024 calls** return zero and leave the
field NULL, with both surrounding guards intact. The old analysis would select
the later pointer argument; the final analysis refuses that summary. Complete
records, serial output, commands, IR/object/executor and disassembly are retained.
[Record hashes](native-counterexample.csv), [machine/image identities](inputs.csv).
This is an isolated native control, not a Linux original-body replacement or a
BPF execution. No BPF program, malicious writer or stack-corrupting probe is
loaded. It is not a differential admission result or a measurement of loop
exhaustion, suspension, faults or cleanup.

## Remaining work and evidence

Unknown assembly/alias/native effects and real construction/publication and
replacement phases still prevent field reads from assuming these proposed
invariants. The saved allocator/zone/printk failures are not rerun: the scan has
saved own admission with incomplete closure, refresh retains a pointer-offset
stop, and source NULL/typed CPU storage obligations remain. No stale failure is
credited as advanced, admitted or lost. Scoped original verification and common
live linking are required when a new executable or checked field fact is emitted.

Current raw is `results/u-field-return-control-20261017/`, including frozen
before/after compiler/header closures, source metadata, actual commands, host
controls, native KVM evidence and the superseded probe. `build.tar.gz` is
member-checked; [identity](archives.csv). Canonical image/IR/BTF are borrowed and
absent from the archive. The unchanged earlier 32-name source/authority packet
and differential summary are retained under `previous-live-handoff/`;
[hashes](retained-handoff.csv), with no new historical execution credit.
Retire owned scratch and preceding already-pushed raw only after publication,
with an inventory persisted before deletion.

After29f55e320 reached origin/main, removed the member-checked owned build and
preceding already-pushed constructor raw root: **3,865 files/226,366,535 logical
bytes** (235,044,864 allocated). The pushed archive SHA was checked again,
and inventory persisted before either deletion. Zero U build trees remain;
current compressed source/tools/metadata/native KVM evidence and the unchanged
32-name source handoff remain. [Retirement inventory](retirement.csv).

The later [symbolic operand batch](../symbolic-field-effects-20261017/analysis.md)
retired this already-pushed raw root after all13 metadata hashes matched its
before tables. The current before archive retains that metadata exactly.
This raw archive, superseded probe and native-control KVM transcripts are now
gone; committed analysis/CSVs retain the historical observations. The unchanged
32-name source/authority/differential-summary packet moved to
`results/u-symbolic-field-effects-20261017/previous-live-handoff/`, with hashes
in the later report. No historical execution is newly repeated.
