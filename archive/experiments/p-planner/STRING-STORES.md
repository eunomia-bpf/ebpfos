# MC string stores (2026-10-06)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

On the matching 1,006-root BusyBox cut cohort (106,793 native events), the
change moves **790 compiled /22 admitted /21 running to 791 /22 /21**.
`dup_task_struct` moves past codegen; its first stock load failure is now
`calling kernel function kmem_cache_alloc_node_noprof is not allowed`.
There is no admission or composed-running gain.

| Matching run | Compiled | Stock admitted | Bound together | Running | Compiled calls | Fallbacks |
|---|---:|---:|---:|---:|---:|---:|
| R control | 790 | 22 | 22 | 21 | 4,805 | 0 |
| P string stores | 791 | 22 | 22 | 21 | 4,410 | 0 |

Both candidate guests exit 0 without console recovery. The composed guest
passes the workload and matches native BusyBox output. Call-count variation
earns no gain. The stock-only guest loads all 791 objects; the composed guest
substitutes all 22 admitted objects together. All 22 control-admitted objects
are byte-identical. Kernel/verifier: matching Linux 7.1.8, pin `6531fb1b5`,
native variant `/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`;
LLVM/Clang 18.1.3. Each guest holds the shared KVM lock, with four vCPUs and
2 GiB. No kernel change, verifier change or budget increase.

Raw: [results/p-string-stores-20261006.tar.gz](../../results/p-string-stores-20261006.tar.gz), including stock and composed
transcripts, per-root build/load tables, final objects, compiler configuration,
native differential logs, and failed intermediate candidates. Control:
[results/r-unified-6531-20261006.tar.gz](../../results/r-unified-6531-20261006.tar.gz). Large source IR and kernel images
remain in the canonical input location, not results.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-string-stores-20261006.tar.gz](../../results/p-string-stores-20261006.tar.gz), [results/r-unified-6531-20261006.tar.gz](../../results/r-unified-6531-20261006.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#string-stores).
