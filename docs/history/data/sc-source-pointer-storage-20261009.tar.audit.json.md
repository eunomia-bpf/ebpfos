# Source-pointer storage: archive integrity audit

Raw: `results/sc-source-pointer-storage-20261009.tar.audit.json`. CSV: [sc-source-pointer-storage-20261009.tar.audit.json.001.csv](sc-source-pointer-storage-20261009.tar.audit.json.001.csv), [sc-source-pointer-storage-20261009.tar.audit.json.inspection.csv](sc-source-pointer-storage-20261009.tar.audit.json.inspection.csv). The inspection CSV preserves the complete saved JSON and prior analysis; the original extract retains its parsed observations.

| Record | Current result | Execution scope |
| --- | --- | --- |
| archive integrity audit | Historical artifact statement retained | No admission or differential test |

It records archive/member hash and gzip checks and no canonical copy. These are artifact-integrity observations, not verifier or workload execution.

The [archive analysis](sc-source-pointer-storage-20261009.tar.gz.md) records the source-pointer candidate, failed coverage/writer-retention checks, actual input distinction and open problems. This review ran no compiler, guest or whole-image batch.

## Retention

Raw is eligible for retirement after this analysis and all linked extracts are pushed and indexed.
