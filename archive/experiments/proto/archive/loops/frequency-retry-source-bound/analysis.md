The source efficiency retry has a two-visit outer bound. Its header Boolean
becomes false on the only backedge, and that backedge requires true. LLVM 18's
implication query alone returns unknown for the actual OR/negation; recognizing
that exact Boolean guard proves the bound without a table-length assumption.
Peeling one visit and ordinary folding remove the retry cycle. Six inner scans
are duplicated, leaving thirteen scans to cut, versus eight loops in the
previous generic form. This is a new bound-recovery/cost question; the earlier
eight-cut admission is the control.

The completed separate KVM pair is
`results/proto-frequency-retry-20261014-02/`. It retains all construction sources,
the selected IR, emitted objects, native oracle, guest logs and verifier logs,
compressed. Actual image hash is `2ffcf02c2e54`, Linux 7.1.8 #6,
Clang/LLD 18.1.3, four vCPUs and 1 GiB per guest. The image includes approved
generic typed-store/global-call contracts; all verifier checks and limits stay.
Canonical inputs and the image are read in place. Temporary work is removed;
no workstream `.build` tree exists to retain after publication.

All 3,270 original native calls match the independent selection/cache model and
observed original clone. All 6,540 compiled comparisons match those results,
complete input bytes and 361,834 ordered source accesses. Every pending call
checks the exact native access prefix, untouched input/cache bytes and result
sentinel. Every completed/invalid re-entry checks the full fixture. The report
independently reconstructs each table visit and all phase counts from the
source operations. Saved-word CSVs describe emitted definitions/stores; no
full compiler-private pending-spill simulation is claimed.

Both cut globals, the checked reader and writer have named independent checks,
limit 1,000,000. Uncut rejects its 8,193-jump sequence after 90,110 processed
instructions. Peeling changes work **1,906→2,402**, record **1,120→1,488 B**,
BPF slots **1,177→1,571** and JIT **6,246→8,416 B**. It removes exactly
**451** pending returns (**115,436→114,985**), one per retry. All thirteen
peeled-form scan phases execute. The fixed 208,928-byte map includes diagnostic
input/trace capacity; it is not the saved-record size. No elapsed-time claim.

Five raw roots record the whole attempt sequence:

- `results/proto-frequency-retry-20261014-preflight/`: the implication query
  finds no proven Boolean candidate; preparation stops before KVM.
- `results/proto-frequency-retry-20261014-preflight-02/`: diagnostic IR confirms
  the source PHI, false latch value and OR-of-negation guard; same preparation
  stop, no KVM. The unknown query was a compiler-analysis limitation.
- `results/proto-frequency-retry-20261014-preflight-03/`: explicit Boolean
  pattern plus peel/fold emits all forms successfully, no KVM requested.
  This ordering peels before installing diagnostic readers. The paired recipe
  instead installs readers first, preserving even a source validation read
  whose unused value could otherwise disappear. This changes the new record
  from 185 to 186 words; the preflight is no execution measurement.
- `results/proto-frequency-retry-20261014-01/`: readers precede peeling;
  3,270 native originals pass. Reused `tc` section selects a networking
  program type unavailable in this NET-disabled image. Uncut and generic loads
  return EINVAL with BTF output only, no processed-instruction verdict; the
  peeled load is never attempted and no compiled comparison executes.
- `results/proto-frequency-retry-20261014-02/`: use the image's configured
  syscall program type and its size-only test-run interface. All comparisons
  above pass. Across 01/02 all three `.text` sections and all entry instruction
  sections are byte-identical; native objects are identical. Section type and
  controller invocation options change. [code-control.csv](code-control.csv)
  records that distinction. An early report tried reading the return-code
  archive while serial transport was still arriving; the saved note records
  that report-only stop. The completed report passes without a code change.

[attempts.csv](attempts.csv) separates preparation, loads and execution.
[measurements.csv](measurements.csv) and [coverage.csv](coverage.csv) contain the
key data. README gives all cut edges, PHI copies, phase meanings and record
ranges; saved-state/source-value CSVs identify every conservative saved value.
The report's fixed source model is report code, not a runtime interpreter.

The measured cost favors retaining the earlier eight-cut recipe for this
shape. A valid finite source bound does not make duplication profitable.
This private fixture grants no live policy/table pointer authority, lifetime,
concurrent-mutation or runtime scheduling proof. WK must measure any compiler
integration: this step adds zero original admissions, native entries or
KOperations, changes no product/kernel code, and runs no whole-image batch.
