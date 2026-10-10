# SC storage-write archive audit

Raw: `results/sc-core-write-provenance-20261009.tar.audit.json`. [Key CSV](sc-core-write-provenance-20261009.tar.audit.json.001.csv) preserves every saved audit field and the previous analysis. The audit names `results/sc-core-write-provenance-20261009.tar.gz`; its [separate analysis](sc-core-write-provenance-20261009.tar.gz.md) and inspection CSV describe the compiler comparison and incomplete diagnostic.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Record saved compression audit without promoting it to execution | 0 | Saved member-hash, gzip CRC and comparison-check results; no new run |

## Current result and open problems

The saved audit reports matching member hashes, a passing gzip CRC, no canonical files copied and passing comparison checks. Its CSV retains the actual archive identity and timing. No audit invocation or independent rerun was recovered here. Compression integrity does not complete the timed-out inspector, close callback targets, establish stock admission or execute Linux. WK admission and separate native/BPF differential remain pending in the linked compiler record.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `e2852bbc`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
