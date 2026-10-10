# Distinct-site archive integrity diagnostic

Raw: `results/sc-optimized-local-storage-site-counts-20261009.tar.audit.json`. [Saved key data](sc-optimized-local-storage-site-counts-20261009.tar.audit.json.001.csv) preserves the complete JSON and former report. [Distinct-site analysis/source CSVs](sc-optimized-local-storage-site-counts-20261009.tar.gz.md) explains the associated counting correction.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Preserve saved archive integrity diagnostics | 0 credited | Saved member hashes and CRC; no execution |

## Current result and open problems

The saved audit records the archive digest, individual member hashes and gzip CRC success. Its key data remains in the CSV. These archive checks do not establish compiler verification, admission or differential execution.

The correction separates existing write-site descriptions from resolved or new sites. It supplies no stock KVM admission, native/BPF differential, boot or BusyBox result. Reading the saved metadata launches no compiler, verifier or guest.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `a5c9dd4e`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
