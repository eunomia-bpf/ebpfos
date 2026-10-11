# Complete-source GCD steps execute with matching results

The complete saved Linux binary GCD admits after cutting its four loop
backedges. Groups of one, four and sixteen steps execute 29,184 input/mutation
comparisons with zero mismatches against the source run in a separate native
KVM guest. This extends [the source-bound experiment](../gcd-source-bound/README.md):
both static-key alternatives remain intact, and execution now covers BPF JIT
code rather than only native builds of the compiler transformation.

Raw: `results/proto-gcd-compiled-steps-20261011/`. The small input is the retained
`results/proto-gcd-source-bound-20261011/unit.bc.gz`, originally selected from
WK; no canonical IR, BTF or image is copied. LLVM/Clang is 18.1.3, BPF v3;
QEMU is 8.2.2. This is a historical lowered function, not the current product
compiler or a fresh whole-image result.

`shape.cpp` clones the source, spills cross-block SSA and PHI values, repeats
spill selection for PHI reloads, and redirects every actual loop backedge to a
pending return. Phase dispatch resumes at the original loop headers. Source
exits store the result and completed phase. The record contains two input
cells, phase, answer and 27 full-width spills: 31 cells / 248 bytes. Each
step is acyclic. Groups use ordinary direct calls with early completion;
no source iteration is discarded and no verifier budget changes.

The canonical stock Linux 7.1.8 #10 guest independently admits the step and
groups. [admission.csv](admission.csv) records 404/419/467 loaded slots,
728/743/791 processed instructions and 62/64/70 states. The original rejects
as infinite after 407 instructions, at instruction 219. [named-checks.csv](named-checks.csv)
retains explicit independent successes for `gcd_step` and both groups.

The native oracle runs only the complete saved source and an independent
Euclidean remainder algorithm in a separate canonical guest; it loads no BPF
program. Its 4,864 records cover 2,432 input pairs under both static-key values:
the 0–31 grid, 32 values around bit-width boundaries, 256 deterministic random
pairs, and 128 pairs sharing a factor of three. All source/reference results
match. The subsequent BPF guest consumes that retained oracle output.
Native versions of the cuts in that guest provide additional per-return state
diagnostics; they do not supply the differential source result.

The execution image is the existing NET-enabled test Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63`, built by GCC 13.3.0, at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`. Its project KOperation
support is present; these objects use standard BPF instructions and no
KOperation or native source callee. The stock BPF JIT executes admitted code
through the configured syscall test-run interface. Its configuration and
compiler/release headers are retained in `final/execution-*.gz`; all three
QEMU commands and serial identities are in [guests.csv](guests.csv). Canonical
admission and this separate-image execution are distinct observations.

For each group, both initial key values and unchanged/mutated input modes give
9,728 completed comparisons. The process is pinned to guest CPU 0. Every
pending return moves the record to the other slot in the BPF data map and
poisons its former slot; native diagnostic state moves to another allocation.
Mutated cases change both input cells and the static key after the first
pending return. Resumption retains captured source values. Each return checks
the entire record, the inactive record and selector, status and final answer.
Completion is sticky and an invalid phase returns 2 without changes.

| Group | Completion calls | Pending returns | Maximum calls | All JIT calls including done/invalid controls |
|---|---:|---:|---:|---:|
| 1 | 177,988 | 168,260 | 101 | 197,444 |
| 4 | 49,228 | 39,500 | 26 | 68,684 |
| 16 | 17,746 | 8,018 | 7 | 37,202 |

[summary.csv](summary.csv) and [matrix.csv](matrix.csv) retain zero status,
record, result, completion, invalid-phase, relocation and test-run errors.
All full case tables and logs stay compressed in raw; compact samples select
the longest call in each input/key/mutation group. These bounded comparisons
are not a general proof of equivalence, a compiled runtime or a performance
measurement. General loop-cut discovery, field/lifetime transport for pointer
loops and WK adoption remain outside this scalar prototype.

Three earlier attempts remain in [attempts.csv](attempts.csv). Attempts 1/2
try the unavailable socket program type on the NET-disabled canonical guest;
all four loads fail before source verification. Attempt 2 adds libbpf debug
output. Attempt 3 changes the entry to the supported syscall type: the steps
admit, but its execution operations fail through the absent test-run driver;
its rc 5 and resulting comparison errors are retained as setup failures.
`final/` supplies all successful execution claims. An initial extractor failed
to match the ANSI-prefixed uname line; matching the actual serial substring
repairs extraction without rerunning any guest.
