# Source-pointer storage: archive integrity audit

Raw: `results/sc-source-pointer-storage-20261009.tar.audit.json`. CSV: [sc-source-pointer-storage-20261009.tar.audit.json.001.csv](sc-source-pointer-storage-20261009.tar.audit.json.001.csv), [sc-source-pointer-storage-20261009.tar.audit.json.inspection.csv](sc-source-pointer-storage-20261009.tar.audit.json.inspection.csv). The inspection CSV preserves the complete saved JSON and prior analysis; the original extract retains its parsed observations.

| Record | Current result | Execution scope |
| --- | --- | --- |
| archive integrity audit | Historical artifact statement retained | No admission or differential test |

It records archive/member hash and gzip checks and no canonical copy. These are artifact-integrity observations, not verifier or workload execution.

The [archive analysis](sc-source-pointer-storage-20261009.tar.gz.md) records the source-pointer candidate, failed coverage/writer-retention checks, actual input distinction and open problems. This review ran no compiler, guest or whole-image batch.

## Retention

Raw was removed by another workstream after this analysis and every linked extract were pushed at `2dc4c43eb`; the published retirement/index record is `69cc5e02d`. M2 found the raw already absent and did not delete it again. Historical paths identify saved inputs; no rerun is claimed.
