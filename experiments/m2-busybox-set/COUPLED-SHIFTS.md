# Coupled bitmap-shift closure join — 2026-10-07

**70/21,462 configured-image functions confirmed closure-complete (0.3262%; +3).**
Thirty-five successful pilot selections now supply 63,552 paired cases with
zero differences. Admissions remain restricted to checked private caller
contexts. Complete subsystem admissions and concurrent component switches
remain **0/0**; all-eBPF boot/BusyBox is untested.

## Source bodies and actual stock admission

U `28164341` supplies original `__bitmap_shift_left`, `__bitmap_shift_right`
and `__bitmap_complement` in one compiled fixture. Each is a source leaf;
the final graph and freshly loaded BTF retain all three plus
`write_closure_driver`, with no external source implementation, unresolved
indirect edge or substituted body. M2 independently loads the exact accepted
object (`ff64b475…`) on the saved canonical `2d3e88d9f` image in real four-vCPU
KVM. Raw stock statistics:

```text
processed 3904 insns (limit 1000000) max_states_per_insn 6 total_states 172 peak_states 159 mark_read 0
```

The separately identified execution bed is `e5604910b`, image SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Its verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
LLVM is 18.1.3. The canonical image remains
`/workspaces/canonical/20261006-2d3e88d9f/`; its saved IR/BTF/config/image
match, while its replaced ELF remains unsuitable for a new denominator.

## Four object variants, three retained failures

| Source exit / code generation | Canonical stock outcome | Analyzed instructions |
| --- | --- | ---: |
| Original distance exit / default | Rejected upper-word read | 3,622 |
| Original distance exit / no LSR | Rejected lower-word read | 4,539 |
| Guarded coupled exit / default | Rejected upper-word read | 3,463 |
| Guarded coupled exit / no LSR | Admitted | 3,904 |

The new default control reports `value_size=144 off=144 size=8` and
`R4 max value is outside of the allowed memory range`. It adds one control
row (14→15), not three independent source failures. Old failure variants
remain in the ledger; repeated loads of one object are not additional rows.
All fifteen recorded context/object failures first fail at load.

The producer's C++ LLVM rule rewrites exactly one guarded paired-PHI loop
exit to compare an existing absolute index with its invariant end. It adds
no source bound, guard, permission, assumption or verifier budget. Two
nonvolatile dynamic clearing intrinsics are expanded by LLVM's ordinary
byte-loop expansion. Standard full-object `llc-18 -disable-lsr` preserves
integer indices in this explicit pilot; the flag alone previously failed.
No lowering or rollout is added by this M2 join. [Rule, checks and limits](../u-imports/BITMAP-SHIFT-BOUNDS.md).

## Differential and source checks

The archived separate native/BPF four-vCPU KVM runs contain 1,024 identical
case records: both shift orders, 256 shifts, and 512 separate-source plus
512 in-place cases. Each case invokes all three source exports; fixture mode
indices are not source-function indices. The [numeric review](bitmap_shift_state_review.py)
independently checks every record's 34 numeric words against 256-bit arithmetic:
complement, intermediate and final values, source, spare words, six guards,
shift and alias mode. Zero differences. This is bounded private-buffer
execution evidence, not arbitrary-size, concurrency or shared-authority proof.

M2 re-extracts original source bitcode from saved linked IR byte-identically,
replays the recorded C++/LLVM clearing and coupled-exit stages, and compares
all five write records and the generated fixture declarations byte-identically.
A freshly built read-only C++ graph tool reproduces original and final graphs.
Twenty-seven recorded tool/input identities and retained artifacts match.
This catches the observed source-input drift; it is not a translation theorem
or a general compiler soundness proof. Producer host controls are recorded in
U's archive; M2's independent new execution is canonical admission only.

## Closure and switching consequences

[IDIOMS.md](IDIOMS.md) is regenerated with 70 admitted/5,857 unverified closed
direct graphs; [MILESTONE.md](MILESTONE.md) joins the same ledger. No candidate
subsystem becomes complete. Pipes remain the smallest measured lifecycle
envelope, with unresolved bodies, indirect calls and assembly obligations.
The read-only [wait operand census](WAIT-EFFECTS.md) remains 86 registration
candidates/85 cleanup sites, 76 nominal matches/51 individual postdominant
cleanups; it supplies no effect ledger or drain proof. Compiled discovery,
reference migration, drain, publication, inverse migration and handover
closures still block the requested real component switch.

Producer raw: `results/u-coupled-bounds-20261007.tar.gz` (SHA256
`c7ff35d187d2d4be968b004f02653ca63f188958c8ee574f47538f0bc54df3e5`).
M2 raw: `results/m2-coupled-shift-round-20261007.tar.gz`, including the exact
accepted and rejected objects, fresh canonical load logs, paired serial logs,
source replay, numeric review and refreshed reports. Every payload is read
back and hash-compared before own expanded results are removed. Large IR
stays in the canonical/producer locations. Removed Python: 0/82.
