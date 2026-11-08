# Replacing the compiled migration runtime

The migration portion of the runtime now has a measured handover between two
compiled resident versions. Independent compiled entry, execution-record, drain
and link code closes its admission. Held calls and explicit saved migration
continuations keep the old runtime selected until their actual work completes
or cancels. New entries after publication use the replacement runtime.

## Target and preparation

The target is the already admitted `runtime/link/compiled/migration.c` component:
begin, advance, abort and publish, together with their inlined helpers,
BTF-generated min/max migrators and the caller driving those operations. It owns
live migration progress and a retained registration journal and is reached
through exported operations. This advances the independent-handover obligation
on the selected min/max component without waiting for another kernel subsystem
or compiler batch. Execution/drain/link and export-journal operations remain
stable dependencies; this is not replacement of the entire runtime.

`run_layout.py --runtime-handover --reorder-layout` emits each runtime variant
as its own BPF object, with the migration engine, generated migrators and caller
prepared together. The second variant requests ordinary internal inlining.
Both implement the same runtime policy; fixture tags identify the actual caller
variant. Min/max retains its two existing typed source graphs and three private
objects. Standard typed ELF linking binds all direct calls before admission.
Both runtime variants refer to the single actual definition of live storage.
The runtime's own layouts stay unchanged in this experiment.

Runtime publication compares symbol, actual BTF prototype and type version of
`ebpfos_migration_begin`, including its owned `ebpfos_migration_domain`, against the retained current
runtime contract. The
prepared entry identifier names the actual resident version-specific driver.
Its scalar callable interface is also checked by typed ELF linking. Compatibility
metadata does not supply executable authority: the bootstrap owns the admitted
program and both resident graphs for this whole run.

## Independent handover and continuations

The independent boundary uses product `execution.c`, `drain.c` and `link.c`.
It owns separate admission, inventory, slots and selection storage. Its manager
has no call into either changing implementation. Its worker takes a scalar
operation and receives a scalar disposition: low word is the errno, high word
says whether that entry retains a continuation. It does not inspect migration
cursor or journal layout. The extractor checks those properties in the actual
lowered entry/dependency IR, including fixed callback references.

A new runtime entry reserves its selected version under the independent writer
and changes pending admission to executing. A returned unfinished prefix keeps
that same record as a saved continuation. Resume checks its incarnation and
changes saved to executing without reopening new admission. The record retains
the old selected graph. It is cleared only after the version-specific caller
and migration work return with no pending work. Ordinary calls inside that
caller and runtime are direct calls, with no per-call switching lookup.

The continuation here is a defined migration restart point after object zero
is copied. It is not an arbitrary saved kernel stack or register frame. The
independent manager can close, inspect and publish without executing the
component it replaces; existing continuations retain permission to finish.

## Real KVM execution

`results/rt-runtime-handover-20261012-08/` runs separate native and eBPF guests
on the same existing L1 image, with four virtual CPUs. Native executes the same
C runtime policy and the unmodified selected Linux min/max algorithm. The
native-only adapter transfers named fields to the original Linux record;
eBPF executes the previously prepared reordered-layout source graphs and
compiled runtime. There is no native fallback or coexistence policy.

Eight trials alternate the runtime and min/max layout versions. Four hold an
actual runtime call after its first generated object copy, before its later
fixed calls and publication. Four return from that prefix with two object
copies and publication still pending. Closing runtime admission makes drain
and publication refuse both holders. Late runtime and source entries refuse
without changing any observed byte. Saved trials also refuse an old incarnation,
cancel through the old runtime while admission is closed, reopen the original
graph and complete more original source work, then finish a fresh continuation.

Every old runtime finishes all three copies, both export updates and layout
publication before its execution record clears. A deliberately expired zero
snapshot refuses runtime publication. A fresh zero permits the new runtime
binding. A new entry then reaches that replacement runtime, starts another
actual partial migration and cancels its own prefix. Superseded source
registrations are removed through the stable ledger; current objects remain
live and callable. No source state or inventory is restored from a snapshot.

Per guest:

| Measurement | Count |
| --- | ---: |
| Runtime publications | 8 |
| Held calls / saved-prefix trials | 4 / 4 |
| Original Linux source calls | 104 |
| Migration cancellations | 12 |
| Late runtime / source entry denials | 64 / 64 |
| Complete observations / per-object rows | 81 / 243 |
| Unexpected failures | 0 |

Native and eBPF match every normalized inventory, binding, cursor, preparation,
journal, export and source-storage byte. Only loaded program/export identifiers
are normalized. Independent extraction checks the live holders, whole-version
caller tags, current active values through cancellation, complete retained
fields before new source calls, stale-zero refusal and replacement re-entry.

`results/rt-runtime-handover-20261012-07/` repeats the full prior min/max layout
differential with the updated ELF preparation pass: eight publications,
97 complete observations, 112 source calls, 16 copy/publication aborts and four
inverse-domain refusals match separate native Linux. Its host controls compile
real external-data imports: matching storage binds; an equal-size reordered
record refuses with `incompatible field #0 names 'first' and 'second'`.
No negative object is loaded or executed. No whole-image batch was run.

## Admission and timings

All four actual syscall roots admit on L1 Linux 7.1.8, LLVM 18.1.3 and the same
retained 23 project passes. The image SHA256 is
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The unchanged verifier limit is 1,000,000 instructions:

| Root | Processed instructions |
| --- | ---: |
| Independent runtime manager | 949 |
| Runtime entry and both changing closures | 32,595 |
| Stable source manager | 3,399 |
| Original min/max entry | 5,766 |

The runtime entry has 5,426 BPF instructions, 36,489 JIT bytes and 26 functions.
Its two actual driver exports have BTF IDs 154/155 and function indices 5/19
in resident program 7. The ordinary source entry remains 1,573 BPF instructions
and 6,954 JIT bytes, with 20 functions. This handover adds operations at runtime
entry/continuation boundaries; it adds no operation inside a Linux min/max call.
Ordinary-call timing was not remeasured.

Eight fixture timing samples, nanoseconds:

| Operation | Native min / median / max | eBPF min / median / max |
| --- | ---: | ---: |
| Runtime binding publication after fresh zero | 60 / 65 / 90 | 300 / 310 / 350 |
| Close request through runtime publication | 258,707 / 426,162 / 611,120 | 269,835 / 410,363 / 545,661 |

The second measurement includes deliberately held work or cancellation, source
work and a fresh continuation, as well as stale-snapshot refusal. Native calls
C directly; eBPF uses a syscall. These samples are neither drain-liveness bounds
nor a native kernel-service comparison. Both graphs remain resident; no
instruction patch or reclamation cost is measured.

## Refusals and repairs

All attempts retain their source/tool inputs and compressed raw output:

- Runs 01/02 stop before loading: the read-only request definition has a byte
  memory ABI, while the external declaration retains a record pointer. Adding
  the schema alone does not reconcile those physical interfaces. The driver
  only needs an operation value, so its interface becomes scalar. Its scalar
  disposition also makes the independent entry unaware of engine-owned layout.
- Run 03 reaches a similar refusal at a generated migrator import. Both
  migrators join the engine/caller compilation closure. Their actual source
  bodies and memory representations are prepared together.
- Run 04 reaches external storage but standard libbpf linking refuses a missing
  BTF variable record. `elf_prepare.cpp` now emits that external variable from a
  retained, complete source declaration after checking the by-value integer/
  array layout against IR. It creates neither a definition nor private storage.
  Unsupported or missing descriptions remain unbound. Member names and types
  come from source debug information; matching/reordered controls exercise the
  standard linker's actual storage comparison.
- Run 05 completes native KVM with 32 controller failures. The replacement probe
  uses a source drain taken before unregistering old registrations; removal
  advances the inventory. The product correctly refuses that stale drain.
  The controller now takes a fresh drain after removal. Run 06 completes both
  guests with no failure. Run 07 passes the existing layout regression and
  external-data controls. Final review retains the current runtime contract as
  the publication requirement, replacing the candidate-derived requirement.
  Run 08 repeats both guests and external-data controls with that binding; all
  values and counts above are from run 08.

Exploratory host controls in run 05 also bind a matching record and refuse
reordered members. The third exploratory label `missing` merely omits the
unused-type retention flag; this small source still retains its type and binds.
It is not a missing-description refusal claim.

The host C++ check also corrected the explicit struct tag where a variable
hides the type name. A standalone post-run host-control invocation found that
run 06's work had already been compressed; those controls now run before the
runner archives work, as measured in run 07. No verifier rule or budget changed.

## Remaining scope

This replaces the migration engine and its compiled caller/migrators with
unchanged runtime layouts, on known task entries and explicit restart points.
It does not discover arbitrary runtime users, change the handover/runtime
layout, replace execution/drain/link or the scheduler/allocator/verifier/JIT,
account for every IRQ/NMI/device/saved-stack holder, or retire executable/storage
references. Static publication carries both variants into resident caller
closures; independently allocated code patching and after-handoff loading remain
open. Min/max has no source callback/timer/work registrations or pointer topology.
Per-process kernels remain deferred. These finite tests are execution evidence,
not a global composition or switching proof.

[Key CSV](handover.csv), [object observations](handover-cases.csv),
[complete storage](handover-storage.csv), [timings](handover-timings.csv),
[the differential extractor](extract_handover.py) and
[shared-data controls](test_global_imports.py) retain the measurements.
Every CSV is below 1 MB. All raw runs cited above remain under `results/`.
