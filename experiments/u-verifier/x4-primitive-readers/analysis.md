# X4: original primitive scalar readers

Can the existing upstream `arg:untrusted` read rule admit original native-entry readers when the production compiler retains their read-only argument facts?

The compiler now examines each original component before outlining. A closed scalar-read graph over an ordinary primitive or void pointee receives that contract. Existing roles, source types and executable LLVM instructions stay intact. Writes, writing atomics, pointer-valued loads, unknown escapes and aggregate argument ABIs grant no new contract. Every component still reaches compilation and kernel loading. The upstream verifier grants read-only untrusted memory with no proven object extent or lifetime; actual reads record option A and use its existing fault handling. No kernel change, separate verifier or runtime check is added.

Both arms freshly compile every matching component from the newest completed W6 context family, selected by a full-source reader scan. Inputs are the W2 linked IR and EXTRACT discovery catalog. The same source-built KVM kernel and retained LLVM 18.1.3 BPF backend serve both arms; only the production driver changes. Exact inputs, kernel patches, commands and setup failures are in [config.json](config.json). This is not a build of the moving shared kernel HEAD.

| Class outcome | Before | After |
|---|---:|---:|
| Components / distinct entry functions compiled | 357 | 357 |
| Verified loads | 0 | 17 |
| Trusted loads | 355 | 338 |
| Unresolved loading failures | 2 | 2 |
| Elapsed KVM comparison seconds, including recovery | 130.941 | 236.119 |

The gain is **17 distinct entry admissions, with no losses**. **14 source functions have every component copy in the complete discovery catalog verified**; these are the conservative catalog function gains. Three gained entries retain another unverified copy and are excluded from that count. [Function movements](function-movements.csv) retain that distinction; no running-image or boot coverage gain is claimed.

The scalar-reader KVM fixture executes ordinary, forwarded and offset reads, NULL handling, and an invalid-address read returning zero. All five newly admitted cases record A; an existing bounded argument remains valid. Nine negative cases retain rejection, including stores through untrusted read-only memory, pointer-valued loads, source record interfaces, escaped pointer results, NULL/short bounded callers and attempts to pass untrusted memory into a stronger bounded contract. The short-object control requires the actual bounds error. Clang specialization and adjacent initialized stack bytes made earlier fixture controls unsuitable; their raw runs are retained and excluded from the final result. [Controls](controls.csv) identify the final pair.

`cmdline_find_option_bool` exceeds the 60-second verification-load measurement limit and remains trusted after a successful trusted load. Fresh recovery guests finish the remaining class. Five diagnostics fill the loader log, and all remaining type, provenance, native-call, write and loop failures stay explicit in [results.csv](results.csv) and the [new ranking](failure-ranking.csv). A verifier rejection is never counted as native. The retained backend predates later COMPILE2 ABI repairs, and this comparison does not claim their gains.

Full `make test` passes: 1,798 host tests and 363 compiler tests, with 33 skips and 198 unsupported compiler cases. Final execution controls pass separately in real KVM. Raw evidence remains in `results/verify3-primitive-readers/`. The rule closes this reader subclass; it does not close the larger context family or replace WK's running whole-image census.
