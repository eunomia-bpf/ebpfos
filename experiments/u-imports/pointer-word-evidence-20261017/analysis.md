# Exact pointer words in field-writer evidence

**Replaceable-in-place gain: 0. Scheduler linked in place: 271/827, new 0.**
This is source evidence for the field-invariant pipeline, not a completed
read contract or original-function execution. Acceptance PoCs #1 and #3 remain
open. No whole-image compilation/admission batch or new KVM run was performed.

Raw host commands, outputs, fixtures and frozen tools are under
`results/u-pointer-word-evidence-20261017/`. [Inputs](inputs.csv) identify the
borrowed prepared Linux IR, matching runtime358 native ELF/BTF and both tools.
Canonical IR, BTF and kernel images are not copied. The paired read-only writer
traversal covers the same 21,046 retained source bodies; every preceding output
hash matches the [prior batch's after tables](preceding-metadata.csv).
[Archive](archives.csv) records the member-checked compressed build snapshot.

The generic rule follows a stored native-width `ptrtoint` word to its original
pointer operands. Integer select/PHI joins must preserve every alternative and
every node must reach a real leaf; one good seed cannot hide a separate cycle.
A zero arm stays nullable. Arithmetic, truncation/widening, memory reloads,
integer freeze, poison/undef and other address spaces provide no pointer proof.
A recovered operand still needs the existing source-origin and use-site NULL
proof. The rule changes no executable instruction, verifier semantics, kernel,
KOperation, budget, CPU instance or lifetime rule.

The complete [writer comparison](writer-changes.csv) changes nine storage
coordinates across eight bodies: `__switch_to`, three interrupt entries,
`switch_mm_irqs_off`, `takeover_tasklets`, `bpf_timer_cb` and
`bpf_async_irq_worker`. All are CPU-storage writes. They now expose their
nullable source operand instead of classifying it solely as an integer address.
Some instructions at the same location still have integer-origin operands;
those obligations remain. The diagnostic table has 6,834→6,838 distinct
value-obligation rows, but its **exact destination set is unchanged**.

Six shared [field records](field-changes.csv) lose nine incorrect integer-origin
counts. **No non-NULL candidate is recovered.** In particular,
[`current_task`](current-task-field.csv) retains one store, one initializer,
two unresolved values and 82,760 unknown writer effects. Its store in
`__switch_to` remains nullable; CPU bring-up, aliases, native writers,
initialization and publication/replacement are not closed by this rule.
All 3,812 scalar field graphs stay open.

Eleven of thirteen complete output tables are byte-identical, including all
173,418 numeric writer/initializer observations, scalar/load permissions,
source destination sites, bounds, effects, constructor summaries and hints.
Only pointer-value obligations and the six integer-origin counts change.
[Table hashes](tables.csv) and [counts](counts.csv) retain the comparison.
Generated hints remain **0 inference / 213 Linux annotations / 1 proposal**;
new annotations 0, total 1; read promotions 0; inserted runtime checks 0.
There is no runtime cost claim because no runtime code changes.

Regressions were checked first. The [separate pushed test repair](regressions.md)
corrects two stale expectations for already-modeled NULL memset and empty
assembly barriers. Both tools pass all 55 corrected existing field-fact cases.
The new [paired word cases](paired-words.csv) pass 21 cases per arm, and the
standalone representation test passes 11 native-width/address-space controls.
The existing field-table suite passes 44 cases and bulk-effect suite 16.
Nine bounded-writer fixtures also pass an explicitly adapted comparison:
only their obsolete requirement that the baseline omit already-landed writers
is replaced with exact before/after pointer-table and field-fact equality.
The executed adapted script is retained in the archive. [Checks](controls.csv).

One older CPU-store suite remains a **known failure in both arms**: it expects
`unknown_base` to be absent, but the existing analysis describes its destination.
All five output tables are byte-identical before/after. That exclusion is not
waived and the suite is not counted as passing. The first legacy bounded-pair
assertion is retained, followed by the corrected adapted invocation. [Open controls](known-controls.csv).

[Saved WK stops](saved-stops.csv) are historical, not fresh loads. Six affected
names in the completed prefix still stop at storage, source assembly or native
ABI preparation; the two BPF callback names are outside that prefix. No member
of the scheduler cut changes. The prior hub checks still leave
`__mod_zone_page_state` at its nullable formal before the CPU reload and
`_prb_read_valid` at nullable/untrusted descriptor arithmetic; they were not
rerun or credited here. The allocator checks remain the saved scoped results,
not new loop completion evidence.

The unchanged prior 32-name source/authority/private-differential-summary packet
is retained under `previous-live-handoff/` with [hashes](retained-handoff.csv).
It grants no new gain; its original live KVM transcripts remain retired.

After `9c98c0e9c` reached origin/main, the member-checked build and the preceding
symbolic-field raw directory were retired: **7,879 files / 208,027,641 logical
bytes** (230,342,656 allocated). The pushed archive SHA was rechecked and the
inventory was fsynced before deleting either explicit owned root. Zero U build
trees remain. Current compressed source/tools/metadata/checks and the unchanged
32-name source packet stay under this report's raw root. [Inventory](retirement.csv).

The raw root `results/u-pointer-word-evidence-20261017/` and its archive are now
**retired**, after its analysis/CSV and the successor product were pushed.
All thirteen after metadata tables survive exactly as the successor's before
tables in `results/u-cpu-writer-roots-20261017/build.tar.gz`. Older before tables,
tools and logs are no longer independently available. The committed extracts
retain their historical scope; the prior GS-suite failure is fixed and rerun
in the successor without changing expectations. The unchanged 32-name source,
authority and private-summary packet moved to the successor's
`previous-live-handoff/`; historical live KVM transcripts remain unavailable.
[Successor](../cpu-writer-roots-20261017/analysis.md),
[table equality](../cpu-writer-roots-20261017/preceding-metadata.csv),
[retirement](../cpu-writer-roots-20261017/retirement.csv).
