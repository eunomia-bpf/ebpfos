# Assembly value effects in whole-image field inference

This is a generated field-proof step, with **replaceable-in-place gain0**.
The current named union is2,319/20,965; **scheduler linked in place271/827,
new0**. That board is independent of this metadata comparison. Per-call cost
and the per-process/agent demonstrations receive no new measurement. No new
KVM, verifier admission, live replacement or native/BPF differential was run.
PoCs#1 and#3 remain open; this step does not count as their acceptance.

## Rule and affected bodies

The shared C++ source-effect rule now proves when assembly cannot assign
source-memory bytes. It binds actual register/immediate/indirect-memory
constraints, encodes the complete native x86 stream, then decodes every emitted
instruction. Empty compiler barriers emit no instruction. Ordinary register
operations and read-only loads can be excluded from the value-writer set.
Optimizer memory attributes do not enter the proof. The source, constraints,
volatility and ordering are retained.

The rule refuses stores, calls, branches, traps, implicit stack writes,
stack-pointer changes and MC unmodeled effects. Unknown operand bundles remain
open even on empty assembly, also correcting the pointer-cell path's former
empty-string shortcut. Unsupported targets, alternate sections, literal bytes,
alignment, relocations and unresolved encodings cannot become a partial proof.
This intentionally does not reuse the broader callback-specific CPU/port/
descriptor summary as an arbitrary field-value invariant. Each discharged site
has an `assembly_preserves_values` effect record. Operand escapes, other
writers, initializers and all applicable phases remain independent obligations.

The paired **read-only source metadata traversal**, not a whole-image compile
or admission batch, uses the same21,046 original bodies and native BTF image.
The complete compiler/header closure and both tools are frozen. All11 before
outputs match the preceding published stored-value batch byte for byte.
[Inputs](inputs.csv), [preceding comparison](preceding-metadata.csv),
[table comparison](tables.csv).

- The assembly value-writer group shrinks29,386→19,096: **10,290 obligations
  discharged across3,881 real functions**.
- Scheduler:793 discharged sites across265 functions, including core functions.
- All-field unknown effects95,553→85,263; all22,594 unresolved scalar spans
  remain. Every173,418 observed write/initializer and every bound is retained.
- Scalar, pointer, source-site, load and numeric-producer evidence is unchanged
  byte for byte. Field facts, hints and scalar-field summaries change only their
  unknown-writer count. Every old effect remains; the10,290 new effect records
  correspond exactly to the10,290 removed unknown rows. No unknown is otherwise
  lost or added.

[Counts](counts.csv), [normalized remaining causes](unknown-classes.csv),
[affected functions](functions.csv), and the three `removed-*.csv` files retain
all affected source identities; each extract is below1MB. These are metadata
advances, not a verifier admission delta. No `advanced/admitted/lost` execution
count is inferred from them.

## Safety and checks

Hint sources remain **inference0 / existing Linux annotations213 / proposals1**
(135RCU,78per-CPU). All3,812 scalar-field graphs remain open. Read promotions0;
new annotations0, production annotation total1; new runtime checks0. No kernel
change, new KOperation, verifier rule or budget change. The existing function's
exact write authority and every typed-store requirement remain intact.

Fifty machine-effect controls cover register/read cases and hidden stores,
atomic updates, calls, raw instruction bytes, sections/relocations, stack and
control changes, unsupported constraints/targets, and unknown bundles. Fourteen
source-call controls retain opaque declarations and LLVM intrinsic semantics.
The pointer-cell suite passes62 source cases plus9 integration checks, including
escaped addresses, malicious writers and invalidation after a NULL write.
The stored-word suite retains18 direct checks and1,184,256 exhaustive small-word
cases. These checks leave the source IR unchanged.

Fourteen new paired field cases preserve all four authority/site/load tables;
12 stored-value,21 writer-bound,11 generated-hint and16 bulk-writer controls
also pass. The latter two suites now use an actual concealed call for their
opaque assembly case; an empty compiler barrier has its own positive control.
The first new C fixture failed because extended assembly needs doubled register
percent signs; the corrected fixture and the failed diagnostic are retained.
The initial scan, stricter stack-pointer follow-up and final scan are all
retained; the final scan supports every count above.
[Field controls](controls.csv), [direct controls](direct-controls.csv).

## Remaining acceptance work

This supplies value-effect evidence only. Module assembly, native declarations,
indirect calls, unresolved destinations, partial initializers and13,191 lifetime
transitions still prevent a complete real field graph. It proves no linked
phase, lifetime, pointee trust, valid CPU instance or hot-read invariant.
`__percpu_layout.hardirq_stack_inuse` still needs those obligations despite
its observed0/1 stores. The current-task proposal remains a checked writer
obligation, not an inferred read fact. The saved zone/printk/allocator bodies
were not rerun; their later stops receive no credit. A real family still needs
all writers, initialization/publication and replacement checked before PoC#1
can close; complete fault/retry cleanup remains PoC#3.

## Evidence retention

Raw commands, diagnostics and frozen compiler/source metadata are under
`results/u-assembly-writers-20261017/`. Its `build.tar.gz` is member checked;
[archive identity](archives.csv) records the SHA, member count and size. Borrowed
canonical IR, BTF and images are absent from the archive. The preceding32-name
live source/authority handoff and differential summary are retained unchanged
under `previous-live-handoff/`; those historical summaries are not new runs.
After push, retire this owned build and the preceding published raw root only
with a persisted inventory, retaining the current compressed evidence.

After2fc2676d2 reached origin/main, removed the owned build and preceding
published stored-value raw root: **5,910 files/279,230,388 logical bytes**.
Every5,883 regular archive members matched; the pushed archive SHA was rechecked
and the inventory was fsynced before deletion. Zero U build trees remain.
Current compressed source/tools/paired metadata and the unchanged32-name source
handoff remain retained. The preceding raw archive and its older host/failed
transcripts are no longer present; all11 preceding after-table hashes match this
step's retained before output. [Inventory](retirement.csv),
[retained handoff](retained-handoff.csv).

After the next [constructor-effect correction](../construction-source-effects-20261017/analysis.md)
was pushed, this step's raw root `results/u-assembly-writers-20261017/` was
retired:74 files/34,925,709 logical bytes. Analysis/CSV extracts were already
pushed. Its raw archive and older failed/host transcripts are no longer retained.
All11 published after-table hashes match the next step's retained before output;
the complete independent source/tool/metadata closure remains compressed there.
The unchanged32-name live source/authority handoff and historical differential
summary are now at `results/u-construction-effects-20261017/previous-live-handoff/`.
[Inventory](../construction-source-effects-20261017/retirement.csv),
[locations/hashes](../construction-source-effects-20261017/retained-handoff.csv).
No new execution or admission follows from retirement.
