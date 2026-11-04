# Product Python findings after the generator removal

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Inspected after `bf36c005` and the kernel/toolchain split in `c2f61029`.
Two untracked runtime drafts were found after the removal; neither was used
to publish a unified measurement. Both findings are now resolved:
`share_route_types.py` was removed, and `unified_cohort.py` was ported to
orchestration only. M2 did not overwrite another lane's drafts.

| Retired draft | Previously observed code production | Deleted dependencies |
| --- | --- | --- |
| `runtime/unified_cohort.py` | `prepare()` emits `entry.ll`, `source.ll` and `args.c`; `finish()` rewrites BPF assembly with `re.sub`; `main()` emits `function_stubs_generated.c` | `generate`, `entry`, field/identity/output contract generators, `prune_unused_route_kfuncs` |
| `runtime/share_route_types.py` | `share()` matches and rewrites generated C with regex, then emits typed accessor definitions and BTF kfunc registrations | `share_route_arg_kfuncs` |

The current `runtime/unified_cohort.py` invokes LLVM passes and `llc` through
subprocesses. Its writes are selections, outcome tables, JSON reports and
compiler logs; it does not construct or rewrite source, IR or ELF. Its tests
generate small C fixtures, which is test code. No product Python reappearance
was found among the Python additions since `bf36c005` at `f5c907ae`.

The host inspection in `results/r-unified-direct-20261005/summary.json`
reports 1,013/1,031 entries ready and 18 `native_btf_function_count_0`
failures. Built, accepted, loaded and running are explicitly null. This is
not a completed end-to-end measurement.

The measurement reporter now reads TSV and execution logs without importing
the deleted `runtime/select_verified_routes.py`. Its regular expressions parse
guest log records only. The legacy census reporter writes history, and cannot
update the unified headline. Historical recipes remain archived diagnostics.

No complete C++ unified direct-entry KVM round exists yet. The old separate
route runs and synthetic census admissions are not a replacement for that
result.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/r-unified-direct-20261005/summary.json`, `results/r-unified-native-abi-20261005/entries.json`, `results/m2-unified-restoration-20261005/python/`, `results/m2-unified-next-20261005/python/restored.tsv`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#product-python).
