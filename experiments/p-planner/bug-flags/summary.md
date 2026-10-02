# BUG/WARN KOperation frontier

The x86 KOperation form table contains three `__bug_table` asm forms:
two `ud2` trap forms and one `lea` form that constructs a warning record.
The same `ud2` form serves Linux `WARN` and `BUG`. The generic LLVM
`p-x86-bug-flags` pass records each callsite's constant flags operand;
`bug_flags_round.py` runs it over saved component IR and groups the
results. `BUGFLAG_WARNING` is bit 0 in
`kernel/include/asm-generic/bug.h`; the x86 `BUG()` macro passes zero and
`__WARN_FLAGS()` sets that bit.

The round-16 coverage file has 140 rows, including one extra `null_blk`
module without saved IR. All **139 available fixed-set closures** were
scanned. They contain 172 retained calls across 75 candidates:

| Semantic class | Calls | Candidates | Flags |
| --- | ---: | ---: | --- |
| Recoverable warning trap | 150 | 72 | 2305 (93), 2307 (57) |
| Terminal BUG trap | 13 | 9 | 0 |
| Warning record construction | 9 | 7 | 2321 (3), 2323 (6) |

No callsite had dynamic or unknown flags. Counts are closure callsites,
so the candidate sets overlap. [classes.tsv](classes.tsv) and
[first-stops.tsv](first-stops.tsv) give the machine-readable totals and
the existing codegen stop overlap. In particular, 49 of the 72
warning-bearing candidates first stop at an x86 register constraint;
only ten first stop at unmapped asm.

The generator now labels the three forms `bug_trap` or `bug_record` with
`callsite_flags_needed`; all remain `unmapped` in its lowering table.
The existing terminal-effect KOperation emits a native infinite wait,
which is not equivalent to either a recoverable warning or a BUG trap.
A future descriptor must preserve warning return behavior, diagnostic
metadata and the terminal case separately. This step changes no BPF
bytecode, verifier behavior or kernel service. Raw per-callsite IR output
and generator tables: `results/p-kop-20261002/bug-flags/`.

The fixed 139-candidate loop was not rerun and remains at its last
measured baseline: **35 codegen, 0 verifier, 0 takeover**. No new KVM
execution or differential test is claimed. Arena compat isolation is
not verification. Next: design a generic recoverable-warning effect
contract and a separate terminal BUG KOperation, then measure whether
either raises whole-tree pass coverage.
