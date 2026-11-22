# Manual changed-version obligations, 2026-11-22

Question: which of the four changed-version obligations can the retained
source-effects tool establish from the published version inputs, without
connecting any check to the product pipeline?

Setup: will Workspace `yunwei356/ebpfos-dev`, code `257f38c86c` (tested
before the final rebase as `fe11dab65d`), published inventory initially read
at `2f9b0c7986`, integrated onto `b9659b0c33` then `c76e12fb9e`.
Clang/LLVM 18 compiled small host fixtures into the single persistent
`.build/verifier/obligation-tests` directory. The existing source reader and
C++ effect comparator are built incrementally with the standalone
`make -C verifier -j$(nproc) obligation-tools` target. No image, kernel,
Native, guest or workload was compiled or executed. This is a source-analysis
experiment, with no execution or performance claim.

The manual commands and config schema are in `verifier/README.md`.
`config.json` lists every tested version explicitly; it asks for a verified
verdict diagnostically, without changing any actual scope policy. Its
candidate selectors use the published records for those versions, not a
baseline function census. `report.json` retains all selected record rows,
per-member missing-input explanations and named premise associations.

| Published version family | Versions | Shared effects | Synchronization | Old-state acceptance | Requested verified verdict |
| --- | ---: | --- | --- | --- | --- |
| M10 job1812: alloc_pid, filemap_get_entry, inet_hash_connect, loop_add | 4 | open | open | open | open: actual execution trusted, proof_skipped=1, despite verified receipt tier |
| UC2 beneficial candidates 2,3,4,8,9 | 5 | open | open | open | discharged from each candidate's published tier=verified, verify_rc=0 record |
| UC1 read/write/rpc/stat/sync, generic and specialized | 10 | open | open | open | open: published normal rejection and trusted tier |

There are 76 independent obligation rows: five discharged published-verdict
rows and 71 open rows. All 57 source-pair obligations remain open because
the real original/candidate compiled kernel LLVM modules are not published
in this checkout. The Git tree contains C variants, configs and results,
but no corresponding production `.bc`/`.ll` pairs in these case directories.
The tool accepts local or committed Git IR directly; the committed E2
`chain.ll` is a behavioral compiler fixture with missing source types and
is kept solely as a Git-input control. It is not substituted for UC1 kernel
IR, nor recompiled into purported workload evidence. Historical paths under
retired `*-inputs` directories were not read. No whole image was rebuilt.

Focused controls: `controls.csv` records 18 passing host controls on the
committed source. They cover complete identity, changed values, disjoint
global commutation, cross-read conflict, declared ownership, unknown calls,
invalid primitive signatures, unchanged/removed RCU, changed lock object,
removed references, all co-running predecessors, missing input isolation,
actual/receipt-only/missing verifier evidence, and report-only CLI/Git input.
One source pair narrows a stored value from `x & 7` to `x & 3`: the actual
retained C++ comparator allows range containment, while the new shared-effect
and old-state rows correctly stay open. A permissive legacy answer never
discharges a changed protocol.

Raw evidence is retained under `results/obligations/controls-01`,
`controls-02`, `controls-03`, and `inventory/run-0`, `inventory/run-1`.
The first control attempt exposed the old fixture's optimized fastcc static
primitives and absent lock annotations; the existing reader marked them
unresolved. The fixture was corrected to use C ABI and source annotations,
and the invalid primitive remains an explicit open control. The second
attempt passed 16 controls; the final attempt added the real containment
counterexample and passed all 18. No reader/comparator restriction changed.

Limits: source/debug extraction, object bindings, valid live aliases and
primitive implementations remain trusted. The caller supplies complete
changed-function/co-running lists and any declared ownership. Integer entry
returns are private results in the old reader's shared-state mode; these
reports do not establish functional refinement or termination. Nonempty
synchronization is discharged only for complete graph identity. Shared
writes leave old-state acceptance open, even with equal write envelopes.
The model's `retained` premise is provider residency, not shared-state
compatibility. Verdict records are historical candidate evidence, not a
new will verifier or guest run. No C/compiler/JIT correspondence is proved.

Full Lean confirmation before the final rebase: job1163,
trial1795318759774837828, `make check LAKE=/workspaces/elan/bin/lake
ELAN_HOME=/workspaces/elan`, `lake build --wfail`, rc0 at
03:39:20–03:39:21 UTC. Exact own request/receipt/worker inspected.
The initial job1162 also passed. Canonical confirmation after the final
rebase: job1164/trial1795318882891577704 on `547eda10e3`, same full command,
rc0 at 03:41:23 UTC. No Lean source changed: 164 files and
1704 theorem/lemma declarations. No supplied formal premise became a derived
theorem in this implementation increment.

Conclusion: the standalone checker is implemented and tested, and reports
every inventory version without refusing one. Real production source
obligations remain explicitly open until their IR pairs are published.
The four formal claims remain done. All product pipelines are unchanged.
