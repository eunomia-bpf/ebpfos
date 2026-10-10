# Distinct-site archive integrity diagnostic

Raw: `results/sc-optimized-local-storage-site-counts-20261009.tar.audit.json`. [Saved key data](sc-optimized-local-storage-site-counts-20261009.tar.audit.json.001.csv) preserves the complete JSON and former report. [Distinct-site analysis/source CSVs](sc-optimized-local-storage-site-counts-20261009.tar.gz.md) explains the associated counting correction.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Preserve saved archive integrity diagnostics | 0 credited | Saved member hashes and CRC; no execution |

## Current result and open problems

The saved audit records the archive digest, individual member hashes and gzip CRC success. Its key data remains in the CSV. These archive checks do not establish compiler verification, admission or differential execution.

The correction separates existing write-site descriptions from resolved or new sites. It supplies no stock KVM admission, native/BPF differential, boot or BusyBox result. Reading the saved metadata launches no compiler, verifier or guest.

## Retention

Raw remains until this report and its CSV are pushed and the actual timestamp is older than a day. [INDEX](INDEX.md) records retirement; historical raw paths identify the original evidence.
