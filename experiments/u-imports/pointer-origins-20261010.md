# U: pointer origins before phase facts

| Rule | Functions newly admitted in WK | Differential test |
| --- | --- | --- |
| Generic SSA-origin accounting excludes poison/integer joins and unproved producers from non-null candidates | Unmeasured; no read promotions or verifier rollout | No new execution; 20 host controls preserve source IR |

The old compiler counted a select of a non-null argument and a poison constant
as two non-null candidates, making the field a candidate. The corrected count
is one, with one integer-address event. Effective nullability was and remains
true; **no unsafe verifier admission occurred**.
[Before/after extract](pointer-origins-counterexample-20261010.csv).

[Twenty safety controls](pointer-origins-controls-20261010.csv) cover source
joins, selects, PHIs, GEPs, freezes, unknown load/call results, cycles, NULL,
initializers and opaque writers. Non-null metadata alone supplies no pointee
origin. The C++ rule changes no instructions, layouts or authority spans.

Only nine canonical core bodies were analyzed, not their closures or the whole
image. [Thirteen field rows](pointer-origins-core-20261010.csv) retain six
integer-address stores in mutex removal, mm teardown and hlist deletion, plus
`list_sort`'s NULL link. Scalar output and pointer-authority spans match the
old compiler. **Annotations added: 0; read promotions: 0.** This subset cannot
establish an image-wide fact or a construction/exclusive/deleted phase.
PX2's [separate native phase evidence](../../archive/experiments/proto/archive/typed-memory/list-tree-writer-phases/README.md)
does not become a non-null annotation; poison is neither NULL nor a live pointer.

Raw: `results/u-pointer-origins-20261010/`: before/after inputs and logs,
`core-{before,after}-*.tsv`, `commands.json`, `identity.json`, tool binaries
and source snapshots. [Identities](pointer-origins-identity-20261010.csv).
LLVM 18.1.3, canonical IR/BTF referenced in place. Initial counterexample-test
and LLVM operator-class build failures are retained as host diagnostics.
No KVM run, kernel change, source guards or duplicate WK batch. Raw retires
only after this analysis and key CSVs are pushed and its archive is verified.

The compiler correction and analysis are pushed as `3bca42d8c`. Raw is
byte-verified in `results/u-pointer-origins-20261010.tar.gz`: **432 files,
4,452,023 raw bytes, 1,969,031 compressed bytes**.
[Inventory/archive hash](pointer-origins-retention-20261010.csv). Loose raw
and the finished `.build/u-pointer-origins/` retire only after this update
and inventory are pushed; canonical inputs and active memory-control builds stay.
