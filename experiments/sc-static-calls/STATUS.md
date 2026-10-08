# SC: whole-image target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Paired registrations and nested initializers (`6997d0bb`) | No new credit in frozen M2 comparison; WK pending | Compiler controls only |
| Single-target direct calls and typed record-array members | Pending next full WK run | Compiler controls pass |
| Read-only callback arrays: initializer set and dispatch | Pending next full WK run | Compiler controls pass; differential pending admission |
| Private mutable callback storage: initializer/store set, SSA equality, writer dependencies | Pending next full WK barrier table and closure count | Compiler controls pass; differential pending admission |
| Constant callbacks at open helper entries: specialize the real body against the source BTF prototype | Pending next full WK barrier table and closure count | Compiler controls and whole-image LLVM verification pass; differential pending admission |

Whole-image LLVM verification passes: **602 static calls / 374 bindings;
35 indirect calls lowered, 3,445 unresolved or unsupported**, including copied
helper bodies. Callback specialization retargets **124 calls to 33 helpers**,
using 79 compiled specializations; 25 calls use the two red-black-tree helpers
(ranked at 1,176 core / 13,680 and 13,678 image roots). Open entries remain open.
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

Raw: `results/sc-core-callback-specialization-20261008.tar.gz`
(`summary.json`, `bindings.json`, `lower-result.json`, `verified-lower.log`,
`controls.log`, `static-controls.log`, `build.log`, `pass.so`, `census.so`,
`controls/argument_taken_fixture*`, `controls/argument_taken-specialized.json`,
`controls/argument_escape_fixture*`). Controls check real helper-body edges,
reuse, incompatible prototypes, address observation and typed writes after
removing a callback parameter. Discovery remains byte-for-byte read-only.
