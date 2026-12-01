# A partial export scan selected an ambiguous symbol

The compiled runtime initially checked each examined export's symbol,
prototype and layout versions, but had no way to distinguish a complete
registry scan from a prefix. A successful match was not evidence that the
unexamined suffix contained no second definition.

## Evidence and correction

[RT's link preparation analysis](../archive/experiments/rt-component-runtime/link-analysis.md)
retains `results/rt-link-20261012-02/`: in separate native and L1 KVM guests,
case 101 requests finish after the first of two matching definitions.
Both return zero, select handle 29 and seal the scan. The following duplicate
gets `-EBUSY`; it does not invalidate the already successful selection.
Both controllers record five assertion failures and exit 11. No executable
binding was published; the measured failure is a metadata selection bug.

The corrected C API begins with the immutable registry's export count,
consumes one export per step and refuses incomplete finish with `-EAGAIN`.
The duplicate remains examinable and then yields `-EEXIST`, clearing the
selection. Run `-03` passes 102 cases/312 snapshots per guest. Run `-04`
records remaining counts and adds empty and distinct-export controls:
104 cases/319 snapshots, all native/compiled observations equal, zero
assertion failures. Each final object admits 269 instructions with unchanged
budgets. The [attempt CSV](../archive/experiments/rt-component-runtime/link-attempts.csv)
keeps the failing case distinct from the fixes.

## Scope and trade-off

The count protects the observed ambiguity condition at publication time,
without work on ordinary calls or a maximum registry size. The loader must
still own an immutable complete registry; a supplied count cannot prove its
origin or prevent concurrent mutation. The opaque handle is not admission
evidence. Direct-call binding, code lifetime and concurrent publication remain
open. A single passing native/compiled comparison would have missed this
shared source bug; a separately stated expected error exposed it.

The complete-update and verified-preparation requirements remain in
[component-switching.md](../history/idioms/component-switching.md), and architecture
rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). This lesson adds no rule.
