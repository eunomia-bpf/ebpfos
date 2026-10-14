# Analysis

Copying `strnchr`'s pure count-exit test onto its back edge removes one empty
resume in each positive count-exhaustion case. Source results and reads
match, but verifier work and code size increase. This is a cut-placement
tradeoff, with no runtime timing or original admission gain.

WK STATUS's blockers/next layer and existing prototype READMEs were checked
first. The `184705Z` BusyBox worklist selects this function as `verifier_limit`
on 841 overlapping paths. The earlier prototype already measured the generic
cut and its final zero-count pending return. Here only a pure source exit
moves relative to that cut. [Exact transformation](README.md).

Four compressed raw roots retain every preparation outcome:

- `results/proto-strnchr-rotation-20261014-preflight/`: LLVM verification
  catches cloned pointer returns in an i64-return wrapper before KVM. Convert
  returns to the actual wrapper type before ordinary function passes.
- `results/proto-strnchr-rotation-20261014-preflight-02/`: valid default LLVM
  loop rotation leaves the original loop unchanged; all objects emit, no KVM.
- `results/proto-strnchr-rotation-20261014-preflight-03/`: explicit pure-header
  exit copying, translated PHIs and the new cut emit successfully; no KVM.
- `results/proto-strnchr-rotation-20261014-01/`: separate native/BPF KVM boots,
  complete controls, named verifier logs, source histories and saved records.

Final image: Linux 7.1.8 #6, Clang/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes approved generic checker extensions, with analyses/budgets
unchanged, and differs from historical WK images. BPF is LLVM 18.1.3/v3.
Native runs the actual original body separately; compiled code uses checked
private bytes, with no native operation substitute. [Attempts](attempts.csv).

All **1,004 native calls / 2,008 compiled comparisons** pass. The report
reconstructs every input byte, native read and pointer result, including
byte target conversion, matching NUL and full-width counts through
`UINT64_MAX`. All **192,440 compiled reads** retain source order and values;
every entry preserves the complete source buffer and expected trace prefix.
[Exits](exits.csv), [coverage](coverage.csv).

The copied i64 zero test runs only after a nonmatching, non-NUL byte; zero
takes the original NULL exit. The original entry/resume guard remains, and
only the nonzero arm returns pending after saving pointer/count PHIs. The
new block has no load, store or call before generic spill insertion.
[Boundaries](boundaries.csv), [saved state](saved-state.csv).

All **192,592 snapshots**—190,584 pending and 2,008 complete—match independent
models of all 128 backing words and two control words. Models use source
arguments, reads, exits and documented predecessor stores, with no emitted-IR
interpreter. Common pending records also agree across forms. Final dead cells
can differ: the control stores header PHIs even on its NUL exit and computes
wrapping `0 - 1` in its final empty header. The model explicitly accounts for
those differences. Done/invalid re-entry preserves every fixture byte.
[Record audit](record-audit.csv).

Pending returns **95,352 → 95,232**, exactly one saved invocation in each
of 120 positive count-only exits; maximum **2,049 → 2,048**. Actual named
checks admit both steps/readers, limit 1,000,000. Work **140 → 156**, BPF
slots **103 → 107**, JIT bytes **544 → 559**. Record/map sizes stay
136/74,768 bytes; step backend stack stays zero. [Measurements](measurements.csv).

Final preflight/executed executable sections match. [Code control](code-control.csv).
Temporary work is removed and all evidence compressed; canonical IR/BTF/images
stay in place. No `.build` tree, new KOperation, native declaration, product
change or whole-image batch. Live buffer typing/lifetime and compiled runtime
resumption remain open. Effectful headers need a separate ordering argument;
the source count is never capped or replaced by the controller's guard.
