# Local-storage archive integrity diagnostic

Raw: `results/sc-optimized-local-storage-20261009.tar.audit.json`. [Saved key data](sc-optimized-local-storage-20261009.tar.audit.json.001.csv) preserves the complete original JSON and former report. [Local-storage analysis](sc-optimized-local-storage-20261009.tar.gz.md) explains the associated rule and host comparison.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Retain actual archive integrity diagnostics | 0 credited | Saved member-hash and CRC checks; no execution |

## Current result and open problems

The saved audit reports matching member hashes and gzip CRC. Its archive digest, checked-member and raw-size data remain in the CSV. It also records that canonical inputs were not copied. These are archive checks, not compiler verification, stock admission or a differential execution.

The associated analysis retains failing early attempts, passing host controls, expanded effect descriptions and remaining uncertainty. This auxiliary record supplies no stock KVM admission, native/BPF differential, boot or BusyBox result. Reading its saved JSON launches no compiler, verifier or guest.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `f36f4477`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
