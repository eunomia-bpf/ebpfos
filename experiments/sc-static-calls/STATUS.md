# SC: whole-image target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Paired registrations and nested initializers (`6997d0bb`) | No new credit in frozen M2 comparison; WK pending | Compiler controls only |
| Single-target direct calls and typed record-array members | Pending next full WK run | Compiler controls pass |
| Read-only callback arrays: initializer set and dispatch | Pending next full WK run | Compiler controls pass; differential pending admission |
| Private mutable callback storage: initializer/store set, SSA equality, writer dependencies | Pending next full WK barrier table and closure count | Compiler controls pass; differential pending admission |

Whole-image LLVM verification passes: **602 static calls / 374 bindings;
34 indirect calls lowered (previously 28), 3,434 unresolved or unsupported**.
Eight globals are encoded: six read-only arrays and two private mutable cells.
All 1,561 nominal field target sets and closed flags are unchanged.
These compiler counts grant no stock-verifier admission or closure credit.

The [ranked queue](PRIORITY.md) puts `clocksource.read` first (1,180 core /
13,723 image roots), then `delay_fn` (1,180 / 13,709). The latter's five calls
now dispatch over its three stored functions; `delay_halt_fn` contributes one
more call over two functions. LLVM proves the private storage does not escape;
all stored values, SSA merges, comparisons and readers must be supported.
Binding entries record source writers. Escaped ops tables retain unresolved
write obligations. WK already runs these passes before extracting units;
acceptance requires its next completed full run and differential evidence.

Raw: `results/sc-call-priority-20261007.tar.gz` (`ranked-bindings.tsv`,
`summary.json`); `results/sc-private-callback-storage-20261007.tar.gz`
(`summary.json`, `bindings.json`, `verified-lower.log`, `lower-result.json`,
`controls.log`, `static-controls.log`, control binding JSONs, `pass.so`,
`census.so`, `build.log`, `lower.log`, `lower-retry.log`,
`lower-result-failed.json`). Two memory-killed attempts are retained.
Lowering now omits diagnostic flow histories while retaining compact BTF
storage types, targets and unknowns; discovery still records histories.
The verified full run peaked at 1.7 GiB. No new closure fixture or KVM run.
