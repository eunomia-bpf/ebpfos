# Analysis

Forwarding compiler-private saved values through SSA during a `strnchr` step
reduces verifier work and code size while retaining every record field,
physical store and pending boundary. The required property is that source
accesses and calls cannot change this exclusively owned record.

WK STATUS's blockers/next layer and existing prototype READMEs were checked
first. The `184705Z` BusyBox worklist records `strnchr` as `verifier_limit` on
841 overlapping paths. The original cut and earlier storage compaction are
already measured. This experiment retains the full record and its stores,
then removes repeated within-entry loads. There is no original admission gain.

`results/proto-strnchr-local-values-20261014-preflight/` contains frozen C++
construction, reader/controller, generic cut dependency, selected source,
IR and all emitted objects; no guest runs. The default source is a one-body
canonical extraction; the executed run reuses this small compressed module.
Canonical IR, BTF and images remain in place. Final preflight/executed
executable sections match exactly. [Code control](code-control.csv).

`results/proto-strnchr-local-values-20261014-01/` contains the completed
separate native/BPF four-vCPU KVM boots, actual verifier logs, byte histories
and record snapshots. Both preparations, KVM controls and the first report
pass without a source or reporting repair. Image: Linux 7.1.8 #6,
Clang/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes approved generic checker extensions, with analyses/budgets
unchanged, and differs from historical WK images. BPF is LLVM 18.1.3/v3.
[Attempts](attempts.csv).

A read-before-overwrite walk from each generated entry finds that only
phase 1 needs incoming saved target/pointer/count words **9/13/14**. Load
them on that dispatch edge, replace saved-field reads with local values,
mirror each retained physical store into its local value, then apply LLVM
register promotion. The original `.bb.3` → `.bb.1` cut, predecessor PHI
stores and result/phase convention remain unchanged. [Exact shape](README.md),
[incoming cells](incoming-cells.csv), [boundaries](boundaries.csv).

The independent report rebuilds every input, native read and source result.
All **1,004 native originals / 2,008 compiled comparisons** pass, with
**192,440 ordered byte reads** and unchanged input bytes after every entry.
All **192,712 snapshots**—190,704 pending and 2,008 complete—match source-based
models of all 128 backing words and two controls. Every paired pending and
completed record is also byte-identical across forms. Done/invalid re-entry
preserves the complete fixture. [Record audit](record-audit.csv),
[exits](exits.csv), [coverage](coverage.csv).

Each form retains 95,352 pending returns, maximum 2,049, including all 120
final zero-count pending cases. Full-width counts through `UINT64_MAX`,
matching NUL and integer-target byte conversion retain source behavior.
No exit-copy transformation or count cap is combined with this optimization.

The actual logs independently check step and reader, limit 1,000,000.
Processed work **140 → 112**, BPF slots **103 → 97**, JIT bytes **544 → 516**.
IR record loads **18 → 7**, stores **18 → 18**, with every store's block/field
ordering retained. Record/map sizes stay 136/74,768 bytes and backend stack
zero. This is code/proof-work evidence, not a runtime-cycle measurement.
[Measurements](measurements.csv), [accesses](record-accesses.csv),
[stores](record-stores.csv).

The fixture reader touches only separate input/control/trace storage, so it
cannot invalidate an SSA-held record value. General compiler ownership and
callee-effect inference remain required before using the rule elsewhere;
memory-safety admission alone does not establish that semantic property.
Live source typing/lifetime and compiled runtime resumption stay open.
All evidence is compressed and temporary work removed. No `.build` tree,
new KOperation, native declaration, product change or whole-image batch.
