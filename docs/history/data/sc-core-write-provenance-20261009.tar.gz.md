# CORE storage-write attribution and incomplete inspector

Raw: `results/sc-core-write-provenance-20261009.tar.gz`. [Inspection and comparison CSV](sc-core-write-provenance-20261009.tar.gz.inspection.csv) preserves the saved attempts, partial per-site records, source writer, complete local inspection, comparison JSON and prior report. [Original companion CSVs](INDEX.md) retain the earlier extracted tables. This review reads saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Complete local storage layouts constrain writes independently of pointer-member pointee graphs; actual call identities still require full pointee/prototype checks | 0 credited | Host baseline/repaired controls and canonical report comparison; stock WK admission and native/BPF execution pending |

## Current result and open problems

The saved comparison resolves selected write sites in `__filemap_add_folio`, `__filemap_remove_folio`, `__xa_erase`, `delete_from_page_cache_batch`, `dump_mapping`, `filemap_get_entry`, `filemap_get_folios_tag`, `find_get_entries`, `find_lock_entries`, `truncate_folio_batch_exceptionals`, `xa_find`, `xa_find_after` and `xas_start`. These are improved effect descriptions, not newly admitted functions. The CSV records the before/after attribution, retained uncertainty and writer expansions. No field set closes; APIC and clock-source obligations remain open.

Saved checks preserve native field target/prototype sets, call identity/target/closure flags, residence identity and parameter bindings. Writer publication expands, and six call-effect rows gain unresolved-field-write uncertainty. Outputs are therefore not all identical. The separate combined candidate changes only outside-CORE effects and was deferred; it is not the saved product rule.

`inspected.json` is empty. Its saved run record reports a timeout and incomplete output; `inspect.cpp` flushes each JSON record separately, leaving usable `inspected.jsonl` rows. The supplemental CSV preserves those partial rows without inventing a finalized JSON result. The earlier terminated inspector and local-inspector segmentation fault remain distinct from the completed local inspection. Earlier control compile/refusal failures remain separate from final passing host controls. The extraction hold is resolved by describing the missing output, not by claiming the timed-out inspector completed.

Canonical IR/BTF were referenced in place. Assembly lifting used the same pre-existing P ELF before/after, which differs from canonical native vmlinux; the CSV preserves that limitation and saved compiler identities. The final canonical pass is the recorded measurement, while inspector instruction positions are diagnostic and may shift in original IR. LLVM verification and source controls establish no stock admission or kernel execution. Kernel boot, BusyBox and native/BPF differential remain open.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `e2852bbc`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
