# Historical configured-image MC and stock record

Raw: `results/p-mc-configured-20261009T055520Z.tar.gz`. This is the saved October 9 snapshot,
not the current WK graph or a new whole-image run. The saved audit labels
it the first-image baseline; no admission delta is inferred.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Historical assembly/MC configuration; per-rule attribution absent | Saved original snapshot: 14,220 compiled, 2,609 own-body admitted, 2,428 closure-complete of 20,965; no newly admitted delta inferred | Saved stock loads only; entries never executed; all-eBPF boot/BusyBox untested |

[Original extract 1](p-mc-configured-20261009T055520Z.tar.gz.001.csv) and
[original extract 2](p-mc-configured-20261009T055520Z.tar.gz.002.csv) retain identities, assembly reports,
subprogram successes, resume commands/controls, interrupted-driver diagnostics,
missing guest records, saved summary and whole-run audit. The audit records
181 failed loads retaining named global-function success: load failure and
own-body admission remain separate. The archived STATUS also records indirect
call, offset-bound and x86-assembly backend failures; their original names and
counts remain in these extracts.

[Named verdict pages](INDEX.md) now stream every original and auxiliary JSONL
record through EOF. Columns preserve original field names; empty cells mean
absent/null, never false. `source` identifies `per-function.jsonl.gz` (original)
or `auxiliary-functions.jsonl.gz` (auxiliary); `line` is the decoded source line.
Original compiled/admitted/closure totals agree with saved summary and audit;
auxiliary measured/compiled/admitted totals agree with saved summary.
The outcome-summary companion retains complete outcome distributions.
Dependency lists, object bytes and complete diagnostics are not copied into
these named-verdict pages; saved summary/ranks remain in the original extract.

The debug-name companion reads the complete headerless table, including its
first record. The [producer](../../../tools/componentizer/whole_kernel/batch_driver.cpp)
prints LLVM function name then `DISubprogram` name, falling back to the LLVM
name; [WK caller](../../../experiments/wk-whole-kernel/run.py) saves that
`--source-names` output. Names are measurements, not new callable bindings.
All companion pages are linked in this run's [index entry](INDEX.md).

The previous text-limit and unresolved-heading diagnostics remain in the
original CSV pages as historical reader observations; the complete supplemental
reads resolve those extraction holds. Reader revision 9's selected logs retain
source coordinates and repetition counts, not repetition order; the earlier
bounded extraction remains in Git history. Artifact counts and ELF metadata
are build diagnostics, not guest execution. No compiler, loader or KVM run was
launched, and no canonical IR/BTF/image was copied.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `5108d5d4`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
