# Bitmap-shift closure failure audit — 2026-10-07

**Headline unchanged: 67/21,462 (0.3122%).** U `f3043d3f` emits three
original source bodies in one private fixture; zero are admitted or running
in that fixture. No generally handled idiom or complete subsystem follows.
The 34 successful selections/62,528 paired cases remain unchanged.

Later evidence: [COUPLED-SHIFTS.md](COUPLED-SHIFTS.md) joins a newly admitted
variant with a guarded coupled-exit rewrite and standard no-LSR codegen. The
counts and failures below remain historical evidence for the earlier variants.

## Stages and counting

| Object variant | Source bodies emitted | Stock admission | BPF cases | First failure |
| --- | ---: | --- | ---: | --- |
| Before clearing expansion | 0 | No object to load | 0 | Compiler write-contract: constant extent required |
| Default clearing prototype | 3 | Rejected | 0 | Source shift-right upper-word read outside map allocation |
| Diagnostic no-LSR | 3 | Rejected | 0 | Source shift-right lower-word read outside map allocation |

The source roots are `__bitmap_shift_left`, `__bitmap_shift_right` and
`__bitmap_complement`. Both rejected objects compose all three roots with
the same private-buffer driver. Default rejection repeats in the producer's
execution guest and its canonical admission guest; it counts once. The no-LSR
object is a second rejected variant of that fixture. These add two ledger
rows (12→14), not six independent source-function rejections. All fourteen
recorded object/context failures first fail at load.

The initial observed compiler error is:

```text
LLVM ERROR: memory intrinsic needs a constant extent contract
```

It occurs in the write-contract pass before codegen. M2 corrected the producer
report's backend attribution. The prototype subsequently uses LLVM's standard
dynamic memset expansion and emits all three roots; source word loops and
the shared private fixture still need stock proof. No clearing-store admission
is established independently by a program rejected at a source read.

## Recorded canonical stock failures

Both producer loads are real four-vCPU KVM on the saved canonical image;
`M2_LOAD_RC=1`, no `LOAD_COMPLETE`, no program execution.

Default:

```text
invalid access to map value, value_size=144 off=144 size=8
R7 max value is outside of the allowed memory range
processed 3622 insns (limit 1000000) max_states_per_insn 10 total_states 190 peak_states 158 mark_read 0
```

Diagnostic no-LSR:

```text
invalid access to map value, value_size=144 off=144 size=8
R2 min value is outside of the allowed memory range
processed 4539 insns (limit 1000000) max_states_per_insn 8 total_states 202 peak_states 171 mark_read 0
```

The read bounds must be established for the source's advancing pointer and
trip counter in the actual caller context. No budget change, assumed relation,
added runtime guard or per-message compiler repair is credited. No-LSR remains
a diagnostic object; it is not added to the pipeline.

The separate producer native-source KVM arm completes 1,024 cases over two
input/call-order groups. The BPF arm has no `CASE` records and fails with
`U_WRITE_RC=1`. **Differential pairs: zero; differences: unmeasured.** Those
native inputs neither add paired cases nor independent per-root failures.
M2 audits retained raw output; it does not rerun a guest or change product code.

## Source replay and effect on closure coverage

M2 repeats the three-root recursive extraction from pinned original IR. Its
bitcode reproduces byte-for-byte; source and final graph reports also match.
The source graph contains three leaf definitions with no external direct
source calls. Both exact rejected-object hashes match archived load inputs,
and their canonical image hashes match the published pin. Source IR, saved raw
BTF and config identities match; the overwritten `vmlinux` is not used.

[IDIOMS.md](IDIOMS.md) is regenerated with the two new control rows. Configured
barriers, closure-wide conditional coverage, small deficits and successful
same-program admissions are unchanged. [MILESTONE.md](MILESTONE.md) remains
current: pipes has eighteen scoped admitted members in its measured envelope;
tmpfs seventeen, ramfs and tty sixteen. Exact complete closures are unresolved.
Complete subsystem admissions/concurrent switches remain **0/0**; compiled
discovery, reference migration, drain, publication, inverse and independent
handover closures are still missing. No all-eBPF boot is established.

## Evidence

| Input | SHA-256 |
| --- | --- |
| Source extraction | `83726a406806123d92a1d19e738e33b2788525794b650393cdffa6e8a8a555af` |
| Default loaded object | `99bd540663392658be83b06b09640cb3c20b913fc9faea1196036ca5c0b22b96` |
| No-LSR loaded object | `e2e8373020c0870de82c171eef08babaeaca721c6a45bb0d55957c5ec581d621` |
| Producer archive | `061f9e575e1e281b2ca4b5b1c96d8012fa34da31488b9592d570b45ebf57108c` |

Source and image: `/workspaces/canonical/20261006-2d3e88d9f/`, Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, Clang/LLVM18.1.3; unchanged
stock verifier source `54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Producer paired-execution bed (no successful BPF arm) is separately identified
as Linux `e5604910b`; no fresh M2 verifier/execution result is inferred.

Raw: `results/m2-shift-rejection-round-20261007.tar.gz`, including exact
rejected objects, producer KVM/verifier/compiler logs, source-graph comparisons,
audit and refreshed closure reports. Every compressed payload is read back and
hash-checked before removing expanded own results. Removed Python: 0/82.
