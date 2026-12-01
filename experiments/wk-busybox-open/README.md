# Open BusyBox native-boundary records

Maintainer decision: [Open boundary for BusyBox](../../archive/history/2026-10-28-native-set.md#open-boundary-for-busybox-operator-decision-2026-10-14), `082fbdb88`. This is the boundary-generation step; **the scoped KVM result is pending the matching registered image**. The active whole-image `221458Z` batch retains its compiler, native list, image and limits. Do not queue this image for the full watcher until the scoped result is published.

The registration input is [native-boundary.def](native-boundary.def): **1,480 registration candidates**, generated from completed `wk-20261013T184705Z` verdicts. The measurement sources are the **1,012 executed functions plus 45 admitted support functions** reached through direct calls or closed indirect targets. Recursion stops at an unadmitted callee, which enters the list; every trace function also remains an independent measurement root. No function with recorded own-body admission enters the generated boundary. The prior trace counts are **65 own-body admitted, 60 closure-complete**; no new admission is claimed here.

[Boundary functions, causes, owners and caller/path counts](boundary.csv), [measurement sources](sources.csv), [cause-first groups](causes.csv), and [counts](counts.csv) are the full extracts; each is below 1 MB. The selected list retains **39 existing native symbols and 25 argument/pointee contracts**. New entries request the original Linux symbol, with no invented prototype or function body. Registration derives registration and contracts from matching-image BTF under the existing type, nullability, trusted-pointer, reference and size checks, and publish unsupported or unavailable originals as failed entries. There are **33 declaration-only targets in the recorded prepared/source census** and **15 names with LLVM suffixes**, retained literally as quoted `.def` arguments. The actual compiler list parser accepts them; this establishes neither BTF availability nor C registration support. Do not silently rename them or provide substitute bodies. Use the actually registered subset for compiler marking and expose failed imports in the scoped result.

**785 trace functions are also native callees in other trace tests.** Their original definitions must remain available for their own eBPF measurement; globally deleting all listed bodies would remove these tests. Each root's compiled body and its outgoing native imports need distinct compiler treatment and named-subprogram evidence. Native bodies receive no eBPF admission credit. **141 measurement sources still contain unresolved indirect calls**; the boundary list closes only recorded complete target sets and does not close these calls by assertion. These are source obligations, not new verifier rejections.

Raw host evidence: `results/wk-busybox-open-20261014/`, including `edges.tsv.gz`, `native-root-source.tsv.gz`, `baseline-definition.json.gz`, `generated-definition.json.gz`, `boundary-calculation.json.gz`, and compressed controls/readback. The census reads the completed prepared IR directly from its consumed-byte cache (`7959f582781f`) and uses the unchanged pinned canonical IR for three trace bodies already imported native in that preparation: `__ns_ref_active_get`, `__ns_ref_active_put`, `current_save_fsgs`. It never copies canonical IR, BTF or images. The latter body's original direct call adds `__rdgsbase_inactive`, making 1,480 rather than the initial 1,479 candidates.

The saved whole-closure graph includes function-address/data dependencies and open binding candidates. Across these measurement sources, **112,925 saved dependency pairs are absent from the direct/closed-call census**; they are excluded from this call-boundary selection. The initial census also counted stock helper calls as unresolved callbacks. Reusing the compiler's helper recognition removes 56 false source flags; the two original native reference helpers add two real unresolved flags, giving 141 rather than 195. Initial output remains compressed. Controls distinguish direct aliases, closed targets, incomplete candidates, address-only references, and marked versus unmarked stock helpers. An independent fixed-point check confirms the frontier and all admitted-support names; the real `.def` parser checks the emitted entries and retained contracts. These are host diagnostics, with **zero new KVM guests** for boundary generation.

`controller-log-scope.json.gz` also retains a progress-reader correction: the shared append-only log has 455 batch-return lines across runs, versus 27 after the active run's cache-join marker at that observation. No progress count is used as a completed admission total or a boundary-selection input.

Reproduce the host extraction with LLVM 18 by building `edge-census.cpp`, feeding the completed prepared-cache bytes to its stdin, and using `--input`/`--select` for the three canonical bodies. `--definition` reads the frozen baseline list through the compiler's parser. Run `boundary.py --parent results/wk-20261013T184705Z --raw results/wk-busybox-open-20261014 --output experiments/wk-busybox-open`. With a matching registered image, whole-kernel will compile and mark the 1,012 independent roots with real admitted support bodies, load them in KVM, and publish the new BusyBox number, failures by cause/owner, and a STATUS line before whole-image adoption.

`publish_scoped.py --watch` publishes the joined root compile worklist before
waiting for KVM. It freezes the complete named root table, emits cause-ranked
groups and owner/compile-loss CSVs under the run's `-compile` analysis directory,
and keeps own-body admission and closure pending. Callee compilation continues
with real bodies. The final audited result publishes the same-root three-part
delta and physical ELF/authority readback before generated objects retire.


## Reproduce boundary extraction

The retained cohort wk-20261013T184705Z supplies1,480registration candidates,1,012executed roots and45admitted support functions. [counts.csv](counts.csv) and [boundary.csv](boundary.csv) retain those source units and first causes;these are boundary counts,not newly verified or executed replacements.

```sh
python3 experiments/wk-busybox-open/boundary.py --parent results/wk-20261013T184705Z --raw results/wk-busybox-open-20261014 --output results/busybox-boundary-example
```

This existing host extractor requires the retained parent census and prepared artifacts. The original named raw directory is `results/wk-busybox-open-20261014/`;the published table has no queue job ID. Its extraction result does not establish a new KVM load or a complete kernel replacement.
