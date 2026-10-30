# Diagnostic counting comparison

Question: why did the per-function report published on October 27 count
1,997 verified bindings while EXTRACT's component transaction counted 105
verified source functions?

Setup: this is a join of saved KVM results, with no new compilation or guest.
[Config](config.json) names the saved binding list, EXTRACT's completed
component census and W2 transaction. The old report covers 20,965 original
functions; the component catalog covers 22,678 distinct source members.
EXTRACT used its retained Linux 7.1.8 snapshot and modified LLVM 18 recipe,
recorded in [its analysis](../../wk-whole-kernel/extract/analysis.md).
These are different preparations, source populations and entry contracts.

Start with `program_context`: **5,757** source members occur in components
whose normal load records that class. Of these, 4,704 finish trusted and
1,053 native. Failures can be nested below a later trusted-load failure;
reading only the final failure would omit 28 affected members. A representative
raw diagnostic is `func 'FSE_buildDTable_wksp' size 1 must be 8`. The report
records byte-sized tracing-context entry loads; it does not establish that
all 5,757 original function bodies fail an independent proof.

| Saved outcome for the old 1,997 names | Fresh component census | W2 transaction |
|---|---:|---:|
| Verified | 83 | 84 |
| Trusted | 1,251 | 1,251 |
| Native | 659 | 658 |
| Absent from this source-member catalog | 4 | 4 |
| Total | 1,997 | 1,997 |

**1,319** old names occur in the context class: 1,129 finish trusted and
190 native. These counts overlap later compiler and load causes; they are
not an additive decomposition of the difference between 1,997 and 105.
The other 21 W2 verified source members are outside the saved old list.
The corresponding fresh census total is 104, including the same 21 names.
EXTRACT already explains the one-function W2/census difference:
`sys_ni_syscall` is loaded canonically by W2, while census selects its
`compat_sys_epoll_pwait` alias and gets `-ESRCH` in both load attempts.

The four old names absent from the component catalog are
`ebpfos_binding_active_invocations`, `ebpfos_binding_invocation_entries`,
`ebpfos_binding_is_retired` and `ebpfos_component_gate_init`.
Their absence is a population difference, not a measured verifier loss.

The old 1,997 counts checked native entry bindings across separate cuts,
with restoration between them. It does not establish simultaneous residency,
execution from boot or a call witness for every body. Its source census
separately reports 3,318 independently admitted bodies, 3,070 complete source
closures and 3,000 prepared entries. None of those units is the component
report's weakest-copy count. In the component report, one native copy makes
the source function native, and otherwise one trusted copy makes it trusted,
even if another entry or copy verifies.

Within the 659 old names now native in the fresh component diagnostic,
non-exclusive recorded causes include 499 with missing real Linux storage
bindings, 177 with inline assembly at the BPF backend, 37 with an unimplemented
backend opcode, 25 with an unbound entry, and 14 with unresolved-symbol load
failures. The existing complete EXTRACT ranking retains the other classes.
These are frozen-recipe outcomes; this join does not measure gains from
subsequent C5, context, native-call or return-contract repairs.

Limits: names allow a set comparison, not a matched compiler experiment.
The original raw per-function run has been retired; its committed checked-name
list and analysis survive. Scope options are unrecorded in both historical
reports. No fully proven total, causal regression or current-image AOT total
can be inferred. [Function rows](functions.csv) and [results](results.csv)
retain the join without copying raw compiler logs or guest archives.

Conclusion: the largest entry-context class explains many changed diagnostic
tiers, but subtracting 105 from 1,997 would mix incompatible counts. Pipeline
and population causes are handed to WK; recorded context and other verifier
classes are handed to U/VERIFY2/VERIFY3. The AOT measurement is separate.

The measurement command's 17 focused controls pass and cover denominator
extraction, failed-image unknowns, nested context failures, source-definition
mismatch, daily scheduling and stderr parity. The complete compiler suite
passes. Full host validation fails; the private-holder publication control
also fails in a fresh process and is handed to V. [Validation](../2026-10-29/validation.json)
records the full check and replay. The counting join is finished. The command
has separate passing focused unit and [KVM controls](../command-kvm/analysis.md); M1 remains open because
the full host check and current-image AOT link do not pass.
